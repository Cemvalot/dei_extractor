import logging
from pathlib import Path
from typing import Optional

import pandas as pd
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from dei_extractor.transform.final_2023 import (
    compute_final,
    load_phase1,
    save_transform_consumptions,
    transform_consumptions,
    write_final,
)

from ..models.responses import ErrorResponse
from ..services.storage import StorageService

logger = logging.getLogger(__name__)
router = APIRouter()

ALLOWED_XLSX = {
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.ms-excel",  # some browsers send legacy type
}
ALLOWED_CSV = {"text/csv", "application/csv", "text/plain"}

ALLOWED_XLSX_EXT = {".xlsx"}
ALLOWED_CSV_EXT = {".csv"}


def _safe_suffix_ok(filename: str, allowed_extensions: set[str]) -> bool:
    return Path(filename).suffix.lower() in allowed_extensions


def _read_uploaded_dataframe(path: Path, suffix: str) -> pd.DataFrame:
    if suffix == ".csv":
        last_error = None
        for encoding in ("utf-8-sig", "utf-8", "cp1253"):
            try:
                return pd.read_csv(path, encoding=encoding)
            except UnicodeDecodeError as exc:
                last_error = exc
        raise ValueError("Could not decode the CSV file") from last_error

    try:
        with pd.ExcelFile(path) as workbook:
            for sheet_name in workbook.sheet_names:
                dataframe = pd.read_excel(workbook, sheet_name=sheet_name)
                if not dataframe.empty and len(dataframe.columns) > 0:
                    return dataframe
    except Exception as exc:
        raise ValueError(f"Could not read the Excel workbook: {exc}") from exc

    raise ValueError("The Excel workbook does not contain a non-empty sheet")


def _validate_consumptions_result(dataframe: pd.DataFrame) -> None:
    if dataframe.empty:
        raise ValueError("The uploaded data file contains no rows")

    if not dataframe["days_diff"].notna().any():
        raise ValueError(
            "No valid consumption dates were found. Check ΗμΈκδοσης and "
            "ΠερίοδοςΚατανάλωσης."
        )

    measurement_columns = [
        "ΑρχικήΚατανάλωση",
        "ΠροηγούμενηΚατανάλωση",
        "ΤελευταίαΚατανάλωση",
        "ΣυνολικήΚατανάλωση",
    ]
    if not dataframe[measurement_columns].notna().any().any():
        raise ValueError(
            "No supported consumption measurements were found in the uploaded file."
        )


@router.post(
    "/",
    responses={400: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
async def transform_phase1(
    phase1: UploadFile = File(..., description="Phase-1 Excel (.xlsx)"),
    year: int = Form(2023),
    keep_str_ids: bool = Form(False),
    class_map: Optional[UploadFile] = File(
        default=None, description="Optional classification CSV"
    ),
):
    """
    Run the Final transformation for the given year and return the Excel file.
    """
    # Basic validation (content-type & filename)
    if not phase1.filename or not _safe_suffix_ok(phase1.filename, ALLOWED_XLSX_EXT):
        raise HTTPException(status_code=400, detail="phase1 must be an .xlsx file")

    if phase1.content_type not in ALLOWED_XLSX:
        logger.warning(f"phase1 content-type {phase1.content_type} not in ALLOWED_XLSX")

    if class_map:
        if (not class_map.filename) or Path(
            class_map.filename
        ).suffix.lower() != ".csv":
            raise HTTPException(status_code=400, detail="class_map must be a .csv file")
        if class_map.content_type not in ALLOWED_CSV:
            logger.warning(
                f"class_map content-type {class_map.content_type} not in ALLOWED_CSV"
            )

    storage = StorageService()
    run_dir = storage.create_run_directory()
    output_dir = run_dir / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        # Save uploads
        phase1_path = storage.save_uploaded_file(
            await phase1.read(), phase1.filename, run_dir
        )
        class_map_path = None
        if class_map:
            class_map_path = storage.save_uploaded_file(
                await class_map.read(), class_map.filename, run_dir
            )
        else:
            # fallback to default mapping if available
            default_map = (
                Path(__file__).resolve().parents[3] / "scripts" / "class_mapping.csv"
            )
            if default_map.exists():
                class_map_path = default_map

        # Transform
        df = load_phase1(str(phase1_path))
        final_df = compute_final(
            df,
            year=year,
            class_map_path=str(class_map_path) if class_map_path else None,
        )

        if keep_str_ids and "ΠΑΡΟΧΗ" in final_df.columns:
            final_df["ΠΑΡΟΧΗ"] = final_df["ΠΑΡΟΧΗ"].astype(str)

        out_name = f"PAROXES_FINAL_{year}.xlsx"
        out_path = output_dir / out_name
        write_final(final_df, str(out_path))

        # Return file
        return FileResponse(
            path=str(out_path),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=out_name,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Transform failed")
        raise HTTPException(status_code=422, detail=f"Transform failed: {e}")
    # NOTE: we rely on background retention cleanup to delete run_dir later


@router.post(
    "/consumptions",
    responses={400: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
async def transform_consumptions_endpoint(
    data_file: UploadFile = File(
        ..., description="DEI invoice data file (.xlsx or .csv)"
    ),
):
    """
    Transform DEI invoice data with field selection based on date differences.

    This endpoint processes DEI invoice data and applies the 60-day threshold logic:
    - If abs(days_diff) > 60: Use "initial/previous" values (Αρχική*, Προηγούμενη*)
    - If abs(days_diff) <= 60: Use "latest/total" values (Τελευταία*, Συνολική*)
    """
    # Basic validation (content-type & filename)
    if not data_file.filename or not _safe_suffix_ok(
        data_file.filename, ALLOWED_XLSX_EXT | ALLOWED_CSV_EXT
    ):
        raise HTTPException(
            status_code=400, detail="data_file must be an .xlsx or .csv file"
        )

    if data_file.content_type not in (ALLOWED_XLSX | ALLOWED_CSV):
        logger.warning(
            f"data_file content-type {data_file.content_type} not in allowed types"
        )

    storage = StorageService()
    run_dir = storage.create_run_directory()
    output_dir = run_dir / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        data_path = storage.save_uploaded_file(
            await data_file.read(), data_file.filename, run_dir
        )
        suffix = data_path.suffix.lower()
        dataframe = _read_uploaded_dataframe(data_path, suffix)
        result_df = transform_consumptions(dataframe)
        _validate_consumptions_result(result_df)

        out_name = "transform_consumptions.xlsx"
        out_path = output_dir / out_name
        save_transform_consumptions(result_df, str(out_path))

        # Return file
        return FileResponse(
            path=str(out_path),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=out_name,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Consumptions transform failed")
        raise HTTPException(
            status_code=422, detail=f"Consumptions transform failed: {e}"
        )
    # NOTE: we rely on background retention cleanup to delete run_dir later
