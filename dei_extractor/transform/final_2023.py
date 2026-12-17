"""
Final 2023 transformation module for converting Phase-1 output to final dataset format.

This module handles the conversion from the filtered Phase-1 Excel file to the final
ΠΑΡΟΧΕΣ 2023 format with proper grouping, calculations, and classification.

Also includes transform_consumptions function for DEI invoice field selection based on date differences.
"""

import logging
import re
import unicodedata
from datetime import date, datetime
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np  # pyright: ignore[reportMissingImports]
import pandas as pd  # pyright: ignore[reportMissingImports]

logger = logging.getLogger(__name__)


def get_target_columns(year: int) -> List[str]:
    """Generate target column names with dynamic year formatting."""
    return [
        "Α/Α",
        "ΠΑΡΟΧΗ",
        "ΑΡΙΘΜΟΣ ΣΥΜΒΟΛΑΙΟΥ ",
        "ΟΝΟΜΑ ",  # Now contains combined name and city
        "ΚΤΗΡΙΟ - ΥΠΟΔΟΜΕΣ (ΝΑΙ / ΟΧΙ)",
        "ΕΙΔΟΣ ΥΠΟΔΟΜΗΣ",
        "ΑΡΧΙΚΗ ΗΜΕΡΟΜΗΝΙΑ ",
        "ΚΑΤΑΓΡΑΦΗ ΣΤΗΝ ΑΡΧΙΚΗ ΗΜΕΡΟΜΗΝΙΑ",
        "ΤΕΛΙΚΗ ΗΜΕΡΟΜΗΝΙΑ ",
        "ΚΑΤΑΓΡΑΦΗ ΣΤΗΝ ΤΕΛΙΚΗ ΗΜΕΡΟΜΗΝΙΑ ",
        "ΣΧΟΛΙΟ",
        f"ΑΡ. ΗΜΕΡΩΝ ΠΡΙΝ ΑΠΟ 1/1/{year}",
        f"ΑΡ. ΗΜΕΡΩΝ ΜΕΤΑ ΤΙΣ 31/12/{year}",
        "ΚΑΤΑΓΡΑΦΟΜΕΝΗ ΠΕΡΙΟΔΟΣ",
        "ΑΡ. ΗΜΕΡΩΝ 2019",
        "ΚΑΤΑΝΑΛΩΣΗ ΚΑΤΑΓΡΑΦΟΜΕΝΗΣ ΠΕΡ. KWH",
        "ΜΕΣΗ ΚΑΤΑΝΑΛΩΣΗ/ΗΜ.",
        f"ΚΑΤΑΝΑΛΩΣΗ {year} KWH",
        f"ΚΑΤΑΝΑΛΩΣΗ ΗΜΕΡΩΝ ΠΡΙΝ ΤΗΣ 1.1.{year}",
        f"ΚΑΤΑΝΑΛΩΣΗ 1.1.{year}",
        f"ΚΑΤΑΝΑΛΩΣΗ 1.1.{year}.1",
        f"ΚΑΤΑΝΑΛΩΣΗ 31.12.{year}",
        "ΔΙΑΦΟΡΑ ΚΑΤΑΝΑΛΩΣΗΣ KWH",
        "Unnamed: 25",
    ]


# Target column names exactly as specified (for backward compatibility)
TARGET_COLUMNS = get_target_columns(2023)

# Infrastructure keywords for classification
INFRASTRUCTURE_KEYWORDS = [
    "ΣΧΟΛΕΙΟ",
    "ΓΥΜΝΑΣΙΟ",
    "ΛΥΚΕΙΟ",
    "ΝΗΠΙΑΓΩΓΕΙΟ",
    "ΔΗΜΑΡΧΕΙΟ",
    "ΥΠΗΡΕΣΙΑ",
    "ΓΗΠΕΔΟ",
    "ΚΛΕΙΣΤΟ",
    "ΚΟΛΥΜΒΗΤΗΡΙΟ",
    "ΑΙΘΟΥΣΑ",
    "ΘΕΑΤΡ",
    "ΚΑΠΗ",
    "ΠΑΙΔΙΚΟΣ",
    "ΠΟΛΥΧΩΡΟΣ",
    "ΑΝΤΛΙΟΣΤΑΣΙΟ",
    "ΔΗΜΟΣ",
    "ΚΟΙΝΟΤΗΤΑ",
    "ΚΟΙΝΟΤΗΣ",
    "ΠΕΡΙΦΕΡΕΙΑ",
    "ΝΟΜΑΡΧΙΑ",
]

# Sector classification mapping
SECTOR_MAPPING = {
    "ΣΧΟΛΕΙΟ": "ΣΧΟΛΕΙΟ",
    "ΓΥΜΝΑΣΙΟ": "ΣΧΟΛΕΙΟ",
    "ΛΥΚΕΙΟ": "ΣΧΟΛΕΙΟ",
    "ΝΗΠΙΑΓΩΓΕΙΟ": "ΣΧΟΛΕΙΟ",
    "ΚΑΠΗ": "ΚΑΠΗ",
    "ΔΗΜΑΡΧΕΙΟ": "ΔΗΜΑΡΧΕΙΑ - ΔΗΜΟΣΙΕΣ ΥΠΗΡΕΣΙΕΣ",
    "ΥΠΗΡΕΣΙΑ": "ΔΗΜΑΡΧΕΙΑ - ΔΗΜΟΣΙΕΣ ΥΠΗΡΕΣΙΕΣ",
    "ΚΟΙΝΟΤΗΣ": "ΔΗΜΑΡΧΕΙΑ - ΔΗΜΟΣΙΕΣ ΥΠΗΡΕΣΙΕΣ",
    "ΚΟΙΝΟΤΗΤΑ": "ΔΗΜΑΡΧΕΙΑ - ΔΗΜΟΣΙΕΣ ΥΠΗΡΕΣΙΕΣ",
    "ΓΗΠΕΔΟ": "ΑΘΛ. ΕΓΚ/ΣΤΑΣΗ",
    "ΚΛΕΙΣΤΟ": "ΑΘΛ. ΕΓΚ/ΣΤΑΣΗ",
    "ΚΟΛΥΜΒΗΤΗΡΙΟ": "ΑΘΛ. ΕΓΚ/ΣΤΑΣΗ",
    "ΑΝΤΛΙΟΣΤΑΣΙΟ": "ΛΟΙΠΕΣ ΥΠΟΔΟΜΕΣ",
}


def load_phase1(path: str) -> pd.DataFrame:
    """
    Load Phase-1 Excel file and perform initial data cleaning.

    Args:
        path: Path to the Phase-1 Excel file

    Returns:
        Cleaned DataFrame with parsed dates and validated data
    """
    logger.info(f"Loading Phase-1 data from {path}")

    # Read the first non-empty worksheet without relying on its display name.
    # DEI exports and user-edited workbooks commonly use localized sheet names.
    with pd.ExcelFile(path) as workbook:
        df = None
        for sheet_name in workbook.sheet_names:
            candidate = pd.read_excel(workbook, sheet_name=sheet_name)
            if not candidate.empty and len(candidate.columns) > 0:
                df = candidate
                break

    if df is None:
        raise ValueError("The Excel workbook does not contain a non-empty worksheet")

    # Clean column names (strip whitespace, normalize spaces)
    df.columns = df.columns.str.strip().str.replace(r"\s+", " ", regex=True)

    logger.info(f"Loaded {len(df)} records with {len(df.columns)} columns")

    # Parse consumption period dates
    df = _parse_consumption_periods(df)

    # Convert numeric columns
    df = _convert_numeric_columns(df)

    # Validate required columns
    required_columns = [
        "ΑρΠαροχής",
        "ΑρΛογαριασμού",
        "ΠερίοδοςΚατανάλωσης",
        "Τελευταία",
        "Προηγούμενη",
        "ΣυνΩΧΒ",
        "Ονοματεπώνυμο_Διεύθυνση",
    ]

    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    return df


def _column_key(value: object) -> str:
    text = unicodedata.normalize("NFKC", str(value)).replace("\ufeff", "")
    return re.sub(r"[\s_\-]+", "", text).casefold()


def _find_column(df: pd.DataFrame, aliases: Sequence[str]) -> Optional[str]:
    columns_by_key = {_column_key(column): column for column in df.columns}
    for alias in aliases:
        column = columns_by_key.get(_column_key(alias))
        if column is not None:
            return column
    return None


def _parse_date_flexible(value) -> pd.Timestamp:
    if value is None:
        return pd.NaT

    try:
        if pd.isna(value):
            return pd.NaT
    except (TypeError, ValueError):
        pass

    if isinstance(value, (datetime, date, pd.Timestamp)):
        return pd.Timestamp(value)

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            return pd.Timestamp(value, unit="D", origin="1899-12-30")
        except (TypeError, ValueError, OverflowError):
            pass

    text = str(value).strip()
    if not text:
        return pd.NaT

    iso_match = re.match(r"^(\d{4})[./-](\d{1,2})[./-](\d{1,2})(?:[ T].*)?$", text)
    if iso_match:
        return pd.to_datetime(
            "-".join(iso_match.groups()), format="%Y-%m-%d", errors="coerce"
        )

    dayfirst_match = re.match(
        r"^(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})(?:[ T].*)?$", text
    )
    if dayfirst_match:
        year = int(dayfirst_match.group(3))
        if year < 100:
            year += 2000
        normalized = (
            f"{int(dayfirst_match.group(1))}/{int(dayfirst_match.group(2))}/{year}"
        )
        return pd.to_datetime(normalized, format="%d/%m/%Y", errors="coerce")

    return pd.to_datetime(text, dayfirst=True, errors="coerce")


def _parse_period_value(value) -> Tuple[pd.Timestamp, pd.Timestamp]:
    if value is None:
        return pd.NaT, pd.NaT

    try:
        if pd.isna(value):
            return pd.NaT, pd.NaT
    except (TypeError, ValueError):
        pass

    text = re.sub(r"\s+", " ", str(value).strip())
    if not text:
        return pd.NaT, pd.NaT

    text = re.sub(r"\s+(?:έως|ως|to)\s+", " - ", text, flags=re.IGNORECASE)
    text = text.replace("–", "-").replace("—", "-")

    parts = re.split(r"\s+-\s+", text, maxsplit=1)
    if len(parts) == 2 and parts[0] and parts[1]:
        start_date = _parse_date_flexible(parts[0])
        end_date = _parse_date_flexible(parts[1])
        if not pd.isna(start_date) and not pd.isna(end_date):
            return start_date, end_date

    date_parts = re.findall(r"\d{1,4}[./-]\d{1,2}[./-]\d{2,4}", text)
    if len(date_parts) >= 2:
        start_date = _parse_date_flexible(date_parts[0])
        end_date = _parse_date_flexible(date_parts[-1])
        if not pd.isna(start_date) and not pd.isna(end_date):
            return start_date, end_date

    return pd.NaT, pd.NaT


def _normalize_consumption_columns(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    aliases = {
        "ΗμΈκδοσης": ("ΗμΈκδοσης", "Ημ. Έκδοσης", "Ημερομηνία Έκδοσης"),
        "ΠερίοδοςΚατανάλωσης": (
            "ΠερίοδοςΚατανάλωσης",
            "Περίοδος Κατανάλωσης",
            "Περίοδος_Κατανάλωσης",
        ),
        "ΠερίοδοςΚατανάλωσης_Αρχή": (
            "ΠερίοδοςΚατανάλωσης_Αρχή",
            "ΠερίοδοςΚατανάλωσης_Αρχική",
            "Περίοδος Κατανάλωσης Αρχή",
            "period_start",
            "start_date",
        ),
        "ΠερίοδοςΚατανάλωσης_Τέλος": (
            "ΠερίοδοςΚατανάλωσης_Τέλος",
            "ΠερίοδοςΚατανάλωσης_Τελική",
            "Περίοδος Κατανάλωσης Τέλος",
            "period_end",
            "end_date",
        ),
        "ΑρΠαροχής": ("ΑρΠαροχής",),
        "ΑρΛογαριασμού": ("ΑρΛογαριασμού",),
        "Ονοματεπώνυμο_Διεύθυνση": (
            "Ονοματεπώνυμο_Διεύθυνση",
            "Ονοματεπώνυμο Διεύθυνση",
        ),
        "Πόλη": ("Πόλη",),
        "Τελευταία": ("Τελευταία", "Τελευταία Κατανάλωση", "latest"),
        "Προηγούμενη": ("Προηγούμενη", "Προηγούμενη Κατανάλωση", "previous"),
        "ΣυνΩΧΒ": ("ΣυνΩΧΒ", "Σύνολο", "Συνολική Κατανάλωση", "total_consumption"),
        "ΣΩΧΒ": ("ΣΩΧΒ",),
        "Κατανάλωση_Αρχική": (
            "Κατανάλωση_Αρχική",
            "ΑρχικήΚατανάλωση",
            "initial_consumption",
        ),
        "Κατανάλωση_Προηγούμενη": (
            "Κατανάλωση_Προηγούμενη",
            "ΠροηγούμενηΚατανάλωση",
            "previous_consumption",
        ),
        "Κατανάλωση_Τελευταία": (
            "Κατανάλωση_Τελευταία",
            "ΤελευταίαΚατανάλωση",
            "latest_consumption",
        ),
        "Κατανάλωση_Σύνολο": (
            "Κατανάλωση_Σύνολο",
            "ΣυνολικήΚατανάλωση",
        ),
        "Λογαριασμός_Αρχική": (
            "Λογαριασμός_Αρχική",
            "ΑρχικήΛογαριασμού",
        ),
        "Λογαριασμός_Αρχική_Προηγούμενη": (
            "Λογαριασμός_Αρχική_Προηγούμενη",
            "ΑρχικήΠροηγούμενηΛογαριασμού",
        ),
    }

    rename = {}
    used = set()
    for canonical, candidates in aliases.items():
        if canonical in result.columns:
            continue
        source = _find_column(result, candidates)
        if source is not None and source not in used:
            rename[source] = canonical
            used.add(source)

    return result.rename(columns=rename)


def _prepare_consumption_columns(df: pd.DataFrame) -> pd.DataFrame:
    result = _normalize_consumption_columns(df)
    combined_column = "ΠερίοδοςΚατανάλωσης"
    if combined_column not in result.columns:
        return result

    parsed_periods = result[combined_column].apply(_parse_period_value)
    parsed_start = pd.Series(
        [period[0] for period in parsed_periods], index=result.index
    )
    parsed_end = pd.Series([period[1] for period in parsed_periods], index=result.index)

    if "ΠερίοδοςΚατανάλωσης_Αρχή" not in result.columns:
        result["ΠερίοδοςΚατανάλωσης_Αρχή"] = parsed_start
    else:
        existing_start = result["ΠερίοδοςΚατανάλωσης_Αρχή"].apply(_parse_date_flexible)
        result["ΠερίοδοςΚατανάλωσης_Αρχή"] = existing_start.fillna(parsed_start)

    if "ΠερίοδοςΚατανάλωσης_Τέλος" not in result.columns:
        result["ΠερίοδοςΚατανάλωσης_Τέλος"] = parsed_end
    else:
        existing_end = result["ΠερίοδοςΚατανάλωσης_Τέλος"].apply(_parse_date_flexible)
        result["ΠερίοδοςΚατανάλωσης_Τέλος"] = existing_end.fillna(parsed_end)

    return result


def _parse_consumption_periods(df: pd.DataFrame) -> pd.DataFrame:
    """Parse ΠερίοδοςΚατανάλωσης into start and end dates."""

    def parse_period(period_str):
        if pd.isna(period_str):
            return pd.NaT, pd.NaT

        # Split on any dash-like separator with optional surrounding whitespace.
        # Real extractor output looks like '19/09/2018 - 18/01/2019'.
        parts = re.split(r"\s*[–—\-–]\s*", str(period_str).strip())
        if len(parts) == 2:
            start_date = _parse_date_flexible(parts[0])
            end_date = _parse_date_flexible(parts[1])
            if not pd.isna(start_date) and not pd.isna(end_date):
                return start_date, end_date

        try:
            logger.warning(f"Could not parse period: {period_str}")
        except Exception:
            pass
        return pd.NaT, pd.NaT

    # Parse periods
    periods = df["ΠερίοδοςΚατανάλωσης"].apply(parse_period)
    df["start_date"] = [p[0] for p in periods]
    df["end_date"] = [p[1] for p in periods]

    # Fall back to the dedicated start/end columns when the combined field
    # failed to parse (both empty for every row).
    combined_missing = df["start_date"].isna().all() or df["end_date"].isna().all()
    if combined_missing:
        if "ΠερίοδοςΚατανάλωσης_Αρχική" in df.columns:
            df["start_date"] = df["ΠερίοδοςΚατανάλωσης_Αρχική"].apply(
                _parse_date_flexible
            )
        if "ΠερίοδοςΚατανάλωσης_Τελική" in df.columns:
            df["end_date"] = df["ΠερίοδοςΚατανάλωσης_Τελική"].apply(
                _parse_date_flexible
            )

    # Calculate period days
    df["period_days"] = (df["end_date"] - df["start_date"]).dt.days

    # Filter out invalid periods (including NaT)
    invalid_mask = (
        (df["period_days"] <= 0) | df["start_date"].isna() | df["end_date"].isna()
    )
    invalid_periods = df[invalid_mask]
    if len(invalid_periods) > 0:
        logger.warning(
            f"Found {len(invalid_periods)} records with invalid periods (days <= 0 or NaT)"
        )
        df = df[~invalid_mask]

    return df


def _convert_numeric_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Convert numeric columns to appropriate types."""

    # Convert meter readings to numeric (force float to handle NaN values)
    for col in ["Τελευταία", "Προηγούμενη", "ΣυνΩΧΒ", "ΣΩΧΒ"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("float64")

    # Convert service ID to string to preserve leading zeros
    df["ΑρΠαροχής"] = df["ΑρΠαροχής"].astype(str)
    df["ΑρΛογαριασμού"] = df["ΑρΛογαριασμού"].astype(str)

    return df


def compute_final(
    df: pd.DataFrame,
    year: int = 2023,
    class_map_path: Optional[str] = None,
    window_days: int = 60,
    target_span_days: int = 365,
) -> pd.DataFrame:
    """
    Compute the final dataset by grouping and calculating metrics for each service.

    Args:
        df: Phase-1 DataFrame
        year: Target year for calculations (default: 2023)
        class_map_path: Optional path to classification mapping CSV

    Returns:
        Final DataFrame with one row per service
    """
    logger.info(f"Computing final dataset for year {year}")

    # Parse periods and convert numeric columns if not already done
    if "start_date" not in df.columns:
        df = _parse_consumption_periods(df)
        df = _convert_numeric_columns(df)

    # Load classification mapping if provided
    class_mapping = _load_classification_mapping(class_map_path)

    # Group by service and compute metrics
    results = []

    for service_id, group in df.groupby("ΑρΠαροχής"):
        try:
            result = _compute_service_metrics(
                group,
                year,
                class_mapping,
                window_days=window_days,
                target_span_days=target_span_days,
            )
            results.append(result)
        except Exception as e:
            logger.error(f"Error processing service {service_id}: {e}")
            continue

    if not results:
        raise ValueError("No valid results generated")

    # Create final DataFrame
    final_df = pd.DataFrame(results)

    # Sort by service ID and assign sequential index
    final_df = final_df.sort_values("ΠΑΡΟΧΗ")
    final_df["Α/Α"] = range(1, len(final_df) + 1)

    # Reorder columns to match target schema
    target_columns = get_target_columns(year)
    final_df = final_df[target_columns]

    logger.info(f"Generated final dataset with {len(final_df)} services")

    return final_df


def _compute_service_metrics(
    group: pd.DataFrame,
    year: int,
    class_mapping: Dict,
    window_days: int = 60,
    target_span_days: int = 365,
) -> Dict:
    """Compute metrics for a single service."""

    # Sort by start date
    group = group.sort_values("start_date")

    # Find the window covering the target year
    window_start, window_end, initial_reading, final_reading = _find_consumption_window(
        group, year, window_days=window_days, target_span_days=target_span_days
    )

    # Calculate core metrics
    captured_days = (window_end - window_start).days
    captured_kwh = final_reading - initial_reading

    # Handle meter reset (final < initial)
    if captured_kwh < 0:
        logger.warning(
            f"Service {group['ΑρΠαροχής'].iloc[0]} has meter reset, using sum method"
        )
        captured_kwh = _calculate_sum_consumption(group, window_start, window_end)

    # Calculate daily consumption rate
    mean_per_day = captured_kwh / captured_days if captured_days > 0 else np.nan

    # Calculate days before/after target year
    year_start = datetime(year, 1, 1)
    year_end = datetime(year, 12, 31)

    days_before_year = (year_start - window_start).days
    days_after_year = (window_end - year_end).days

    # Calculate interpolated readings at year boundaries
    reading_at_year_01_01, reading_at_year_12_31 = _interpolate_readings(
        group,
        year_start,
        year_end,
        window_start,
        window_end,
        initial_reading,
        final_reading,
    )

    # Calculate year consumption as difference between interpolated readings
    consumption_year = (
        reading_at_year_12_31 - reading_at_year_01_01
        if not pd.isna(reading_at_year_12_31) and not pd.isna(reading_at_year_01_01)
        else np.nan
    )

    # Calculate consumption before year (prorated)
    consumption_before_year = (
        mean_per_day * days_before_year if not pd.isna(mean_per_day) else np.nan
    )

    # Calculate absolute reading at year start
    reading_at_year_01_01_abs = (
        abs(reading_at_year_01_01) if not pd.isna(reading_at_year_01_01) else np.nan
    )

    # Get service information
    service_id = group["ΑρΠαροχής"].iloc[0]
    account_id = group["ΑρΛογαριασμού"].iloc[0]
    site_name = group["Ονοματεπώνυμο_Διεύθυνση"].iloc[0]
    city = group["Πόλη"].iloc[0] if "Πόλη" in group.columns else ""

    # Clean site name
    clean_name = _clean_site_name(site_name)

    # Create filtered column combining name/address and city
    filtered_name = _create_filtered_name(clean_name, city)

    # Classify infrastructure
    infrastructure_flag, facility_type, subtype, sector = _classify_infrastructure(
        clean_name, group, class_mapping
    )

    return {
        "Α/Α": np.nan,  # Will be set later
        "ΠΑΡΟΧΗ": service_id,
        "ΑΡΙΘΜΟΣ ΣΥΜΒΟΛΑΙΟΥ ": account_id,
        "ΟΝΟΜΑ ": filtered_name,  # Combined name and city (replaces old ΟΝΟΜΑ)
        "ΚΤΗΡΙΟ - ΥΠΟΔΟΜΕΣ (ΝΑΙ / ΟΧΙ)": infrastructure_flag,
        "ΕΙΔΟΣ ΥΠΟΔΟΜΗΣ": facility_type,
        "ΑΡΧΙΚΗ ΗΜΕΡΟΜΗΝΙΑ ": window_start,
        "ΚΑΤΑΓΡΑΦΗ ΣΤΗΝ ΑΡΧΙΚΗ ΗΜΕΡΟΜΗΝΙΑ": initial_reading,
        "ΤΕΛΙΚΗ ΗΜΕΡΟΜΗΝΙΑ ": window_end,
        "ΚΑΤΑΓΡΑΦΗ ΣΤΗΝ ΤΕΛΙΚΗ ΗΜΕΡΟΜΗΝΙΑ ": final_reading,
        "ΣΧΟΛΙΟ": "",
        f"ΑΡ. ΗΜΕΡΩΝ ΠΡΙΝ ΑΠΟ 1/1/{year}": days_before_year,
        f"ΑΡ. ΗΜΕΡΩΝ ΜΕΤΑ ΤΙΣ 31/12/{year}": days_after_year,
        "ΚΑΤΑΓΡΑΦΟΜΕΝΗ ΠΕΡΙΟΔΟΣ": captured_days,
        "ΑΡ. ΗΜΕΡΩΝ 2019": 365,
        "ΚΑΤΑΝΑΛΩΣΗ ΚΑΤΑΓΡΑΦΟΜΕΝΗΣ ΠΕΡ. KWH": captured_kwh,
        "ΜΕΣΗ ΚΑΤΑΝΑΛΩΣΗ/ΗΜ.": mean_per_day,
        f"ΚΑΤΑΝΑΛΩΣΗ {year} KWH": consumption_year,
        f"ΚΑΤΑΝΑΛΩΣΗ ΗΜΕΡΩΝ ΠΡΙΝ ΤΗΣ 1.1.{year}": consumption_before_year,
        f"ΚΑΤΑΝΑΛΩΣΗ 1.1.{year}": reading_at_year_01_01,
        f"ΚΑΤΑΝΑΛΩΣΗ 1.1.{year}.1": reading_at_year_01_01_abs,
        f"ΚΑΤΑΝΑΛΩΣΗ 31.12.{year}": reading_at_year_12_31,
        "ΔΙΑΦΟΡΑ ΚΑΤΑΝΑΛΩΣΗΣ KWH": consumption_year,  # Duplicate as per sample
        "Unnamed: 25": sector,
    }


def _interpolate_readings(
    group: pd.DataFrame,
    year_start: datetime,
    year_end: datetime,
    window_start: datetime,
    window_end: datetime,
    initial_reading: float,
    final_reading: float,
) -> Tuple[float, float]:
    """
    Interpolate meter readings at year boundaries using linear interpolation.

    Args:
        group: Service data group
        year_start: Start of target year (1/1/{year})
        year_end: End of target year (31/12/{year})
        window_start: Start of consumption window
        window_end: End of consumption window
        initial_reading: Reading at window start
        final_reading: Reading at window end

    Returns:
        Tuple of (reading_at_year_start, reading_at_year_end)
    """
    # If target date is before or at window start, use initial reading
    if year_start <= window_start:
        reading_at_year_start = initial_reading
    # If target date is after or at window end, use final reading
    elif year_start >= window_end:
        reading_at_year_start = final_reading
    else:
        # Linear interpolation within the window
        total_days = (window_end - window_start).days
        days_from_start = (year_start - window_start).days
        if total_days > 0:
            interpolation_factor = days_from_start / total_days
            reading_at_year_start = (
                initial_reading
                + (final_reading - initial_reading) * interpolation_factor
            )
        else:
            reading_at_year_start = initial_reading

    # Same logic for year end
    if year_end <= window_start:
        reading_at_year_end = initial_reading
    elif year_end >= window_end:
        reading_at_year_end = final_reading
    else:
        # Linear interpolation within the window
        total_days = (window_end - window_start).days
        days_from_start = (year_end - window_start).days
        if total_days > 0:
            interpolation_factor = days_from_start / total_days
            reading_at_year_end = (
                initial_reading
                + (final_reading - initial_reading) * interpolation_factor
            )
        else:
            reading_at_year_end = initial_reading

    return reading_at_year_start, reading_at_year_end


def _find_consumption_window(
    group: pd.DataFrame, year: int, window_days: int = 60, target_span_days: int = 365
) -> Tuple[datetime, datetime, float, float]:
    """Find the consumption window covering the target year using settlement-based span selection with fallbacks."""

    from dei_extractor.logic.span_selection import Bill, select_year_span

    # Ensure deterministic order and reset index to map selections back
    group_sorted = group.sort_values("start_date").reset_index(drop=True)

    # Prepare settlement flag; if column missing, treat all as settlements to avoid empty candidate set
    has_settlement = "Εκαθαριστικός" in group_sorted.columns

    def to_bool(x) -> bool:
        if isinstance(x, bool):
            return x
        if x is None or (isinstance(x, float) and pd.isna(x)):
            return False
        s = str(x).strip().lower()
        return s in {"true", "1", "yes", "y", "ναι", "nai"}

    bills: List[Bill] = []
    for idx, row in group_sorted.iterrows():
        start_ts = row["start_date"]
        end_ts = row["end_date"]
        if pd.isna(start_ts) or pd.isna(end_ts):
            continue
        is_settlement = to_bool(row["Εκαθαριστικός"]) if has_settlement else True
        bills.append(
            Bill(
                is_settlement=is_settlement,
                period_start=start_ts.date(),
                period_end=end_ts.date(),
                row_index=idx,
            )
        )

    # Try selection by settlement windows
    res = select_year_span(
        bills, year=year, window_days=window_days, target_span_days=target_span_days
    )

    # If successful, map back to rows and return readings
    if res.start is not None and res.end is not None:
        start_row = (
            group_sorted.iloc[res.start.row_index]
            if res.start.row_index is not None
            else group_sorted.iloc[0]
        )
        end_row = (
            group_sorted.iloc[res.end.row_index]
            if res.end.row_index is not None
            else group_sorted.iloc[-1]
        )
        window_start = pd.to_datetime(start_row["start_date"])
        window_end = pd.to_datetime(end_row["end_date"])
        initial_reading = (
            float(start_row["Προηγούμενη"])
            if "Προηγούμενη" in start_row
            else float("nan")
        )
        final_reading = (
            float(end_row["Τελευταία"]) if "Τελευταία" in end_row else float("nan")
        )
        return window_start, window_end, initial_reading, final_reading

    # Fallback to legacy heuristic if settlement selection not possible
    year_start = datetime(year, 1, 1)
    year_end = datetime(year, 12, 31)

    contains_start = group[
        (group["start_date"] <= year_start) & (group["end_date"] >= year_start)
    ]
    contains_end = group[
        (group["start_date"] <= year_end) & (group["end_date"] >= year_end)
    ]

    if len(contains_start) > 0:
        window_start_period = contains_start.sort_values("start_date").iloc[0]
        window_start = window_start_period["start_date"]
        initial_reading = window_start_period["Προηγούμενη"]
    else:
        preceding = group[group["end_date"] < year_start]
        if len(preceding) > 0:
            window_start_period = preceding.sort_values("end_date").iloc[-1]
            window_start = window_start_period["start_date"]
            initial_reading = window_start_period["Προηγούμενη"]
        else:
            window_start_period = group.sort_values("start_date").iloc[0]
            window_start = window_start_period["start_date"]
            initial_reading = window_start_period["Προηγούμενη"]

    if len(contains_end) > 0:
        window_end_period = contains_end.sort_values("end_date").iloc[0]
        window_end = window_end_period["end_date"]
        final_reading = window_end_period["Τελευταία"]
    else:
        following = group[group["start_date"] > year_end]
        if len(following) > 0:
            window_end_period = following.sort_values("start_date").iloc[0]
            window_end = window_end_period["end_date"]
            final_reading = window_end_period["Τελευταία"]
        else:
            window_end_period = group.sort_values("end_date").iloc[-1]
            window_end = window_end_period["end_date"]
            final_reading = window_end_period["Τελευταία"]

    return window_start, window_end, initial_reading, final_reading


def _calculate_sum_consumption(
    group: pd.DataFrame, window_start: datetime, window_end: datetime
) -> float:
    """Calculate total consumption by summing ΣυνΩΧΒ across the window."""

    # Filter periods within the window
    window_periods = group[
        (group["start_date"] >= window_start) & (group["end_date"] <= window_end)
    ]

    if len(window_periods) == 0:
        return 0.0

    # Sum consumption
    total_consumption = window_periods["ΣυνΩΧΒ"].sum()

    return total_consumption


def _clean_site_name(name: str) -> str:
    """Clean and normalize site name."""
    if pd.isna(name):
        return ""

    # Convert to string and uppercase
    name = str(name).upper()

    # Normalize spaces
    name = re.sub(r"\s+", " ", name).strip()

    # Remove duplicated words (simple approach)
    words = name.split()
    cleaned_words = []
    for word in words:
        if word not in cleaned_words or word not in ["ΔΗΜΟΣ", "ΚΟΙΝΟΤΗΤΑ"]:
            cleaned_words.append(word)

    return " ".join(cleaned_words)


def _create_filtered_name(name: str, city: str) -> str:
    """Create filtered column combining name/address and city."""
    if pd.isna(name):
        name = ""
    if pd.isna(city):
        city = ""

    # Convert to string and uppercase
    name = str(name).upper().strip()
    city = str(city).upper().strip()

    # If city is already in the name, just return the name
    if city and city in name:
        return name

    # Combine name and city
    if name and city:
        return f"{name} - {city}"
    elif name:
        return name
    elif city:
        return city
    else:
        return ""


def _classify_infrastructure(
    name: str, group: pd.DataFrame, class_mapping: Dict
) -> Tuple[str, str, str, str]:
    """Classify infrastructure type based on name and category."""

    # Determine facility type first
    facility_type = "ΛΟΙΠΑ"
    if "ΚατηγορίαΤιμολογίου" in group.columns:
        category = group["ΚατηγορίαΤιμολογίου"].iloc[0]
        if pd.notna(category):
            facility_type = str(category).upper()

    # CRITICAL: If ΕΙΔΟΣ ΥΠΟΔΟΜΗΣ == "ΦΟΠ", then NEVER classify as infrastructure
    if facility_type == "ΦΟΠ":
        infrastructure_flag = "ΟΧΙ"
        subtype = "ΟΧΙ"
        sector = "ΛΟΙΠΕΣ ΥΠΟΔΟΜΕΣ"
    else:
        # Check for infrastructure keywords only for non-ΦΟΠ cases
        is_infrastructure = any(keyword in name for keyword in INFRASTRUCTURE_KEYWORDS)
        infrastructure_flag = "ΝΑΙ" if is_infrastructure else "ΟΧΙ"

        # Determine subtype
        subtype = "ΛΟΙΠΑ"
        if "ΑΝΤΛΙΟΣΤΑΣΙΟ" in name:
            subtype = "ΑΝΤΛΙΟΣΤΑΣΙΟ"
        elif is_infrastructure:
            subtype = "ΝΑΙ"
        else:
            subtype = "ΟΧΙ"

        # Determine sector
        sector = "ΛΟΙΠΕΣ ΥΠΟΔΟΜΕΣ"
        for keyword, sector_name in SECTOR_MAPPING.items():
            if keyword in name:
                sector = sector_name
                break

    # Apply custom mapping if provided (but ΦΟΠ overrides)
    if class_mapping and facility_type != "ΦΟΠ":
        for pattern, sub, buck in class_mapping:
            if pattern in name:
                subtype = sub
                sector = buck
                break

    return infrastructure_flag, facility_type, subtype, sector


def _load_classification_mapping(path: Optional[str]) -> List[Tuple[str, str, str]]:
    """Load custom classification mapping from CSV file."""
    if not path or not Path(path).exists():
        return []

    try:
        mapping_df = pd.read_csv(path)
        if len(mapping_df.columns) >= 3:
            return list(
                zip(mapping_df.iloc[:, 0], mapping_df.iloc[:, 1], mapping_df.iloc[:, 2])
            )
    except Exception as e:
        logger.warning(f"Could not load classification mapping from {path}: {e}")

    return []


def rename_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Rename specific columns to match the required format."""
    rename_map = {"ΚΑΤΑΝΑΛΩΣΗ 1.1.2023.1": "ΚΑΤΑΝΑΛΩΣΗ 1.1.2023 Πραγματικό"}
    return df.rename(columns=rename_map)


def format_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Format date columns to dd/mm/yyyy string format."""
    for col in ["ΑΡΧΙΚΗ ΗΜΕΡΟΜΗΝΙΑ ", "ΤΕΛΙΚΗ ΗΜΕΡΟΜΗΝΙΑ "]:
        if col in df.columns:
            # Convert to datetime (if not already)
            df[col] = pd.to_datetime(df[col], errors="coerce")
            # Display as string dd/mm/yyyy
            df[col] = df[col].dt.strftime("%d/%m/%Y")
    return df


def write_final(
    df: pd.DataFrame, path: str, decimals_mode: str = "round", year: int = 2023
):
    """
    Write final dataset to Excel file with proper formatting and number formatting.

    Args:
        df: Final DataFrame
        path: Output file path
        decimals_mode: "round" (default) or "truncate" for 2-decimal formatting
    """
    from dei_extractor.utils.number_format import enforce_two_decimals

    logger.info(
        f"Writing final dataset to {path} with {decimals_mode} mode for 2-decimal formatting"
    )

    # 1. rename columns
    df = rename_columns(df)

    # 2. enforce numbers 2 decimals
    df = enforce_two_decimals(df, mode=decimals_mode)

    # 3. format dates
    df = format_dates(df)

    # 3. export with Excel formatting
    with pd.ExcelWriter(path, engine="xlsxwriter") as writer:
        # Write main data
        df.to_excel(writer, sheet_name="Sheet1", index=False)

        # Get workbook and worksheet
        workbook = writer.book
        worksheet = writer.sheets["Sheet1"]

        # Format header
        header_format = workbook.add_format(
            {"bold": True, "text_wrap": True, "valign": "top", "border": 1}
        )

        # Apply header format
        for col_num, value in enumerate(df.columns.values):
            worksheet.write(0, col_num, value, header_format)

        # Freeze top row
        worksheet.freeze_panes(1, 0)

        # Set column widths and apply number formatting
        numfmt_2dec = workbook.add_format({"num_format": "0.00"})
        numfmt_int = workbook.add_format({"num_format": "0"})
        for col_num, column in enumerate(df.columns):
            # Use vectorized string length to avoid calling len() on non-string values
            max_length = max(df[column].astype(str).str.len().max(), len(str(column)))
            if pd.api.types.is_numeric_dtype(df[column]):
                # Check if column has decimal values to determine format
                has_decimals = (
                    df[column]
                    .apply(
                        lambda x: (
                            not pd.isna(x) and x != int(x)
                            if isinstance(x, (int, float))
                            else False
                        )
                    )
                    .any()
                )
                if has_decimals:
                    # Apply 2-decimal format for columns with decimal values
                    worksheet.set_column(
                        col_num, col_num, min(max_length + 2, 50), numfmt_2dec
                    )
                else:
                    # Apply integer format for columns with only whole numbers
                    worksheet.set_column(
                        col_num, col_num, min(max_length + 2, 50), numfmt_int
                    )
            else:
                # Regular formatting for non-numeric columns
                worksheet.set_column(col_num, col_num, min(max_length + 2, 50))

        # Create metadata sheet
        _create_metadata_sheet(workbook, year)

    logger.info(f"Successfully wrote {len(df)} records to {path}")


def _create_metadata_sheet(workbook, year: int = 2023):
    """Create metadata sheet with column descriptions."""

    metadata = [
        ["Column", "Description", "Formula/Notes"],
        ["Α/Α", "Sequential index", "Auto-generated 1..N"],
        ["ΠΑΡΟΧΗ", "Service/Meter ID", "From ΑρΠαροχής"],
        ["ΑΡΙΘΜΟΣ ΣΥΜΒΟΛΑΙΟΥ ", "Account/Contract number", "From ΑρΛογαριασμού"],
        [
            "ΟΝΟΜΑ ",
            "Site name and address with city",
            "Combined Ονοματεπώνυμο_Διεύθυνση + Πόλη",
        ],
        [
            "ΚΤΗΡΙΟ - ΥΠΟΔΟΜΕΣ (ΝΑΙ / ΟΧΙ)",
            "Infrastructure flag",
            "Keyword-based classification",
        ],
        ["ΕΙΔΟΣ ΥΠΟΔΟΜΗΣ", "Facility type", "From ΚατηγορίαΤιμολογίου or inferred"],
        ["ΑΡΧΙΚΗ ΗΜΕΡΟΜΗΝΙΑ ", "Window start date", "Period containing 2023-01-01"],
        [
            "ΚΑΤΑΓΡΑΦΗ ΣΤΗΝ ΑΡΧΙΚΗ ΗΜΕΡΟΜΗΝΙΑ",
            "Initial meter reading",
            "Προηγούμενη at window start",
        ],
        ["ΤΕΛΙΚΗ ΗΜΕΡΟΜΗΝΙΑ ", "Window end date", "Period containing 2023-12-31"],
        [
            "ΚΑΤΑΓΡΑΦΗ ΣΤΗΝ ΤΕΛΙΚΗ ΗΜΕΡΟΜΗΝΙΑ ",
            "Final meter reading",
            "Τελευταία at window end",
        ],
        ["ΣΧΟΛΙΟ", "Comments", "Empty by default"],
        [
            f"ΑΡ. ΗΜΕΡΩΝ ΠΡΙΝ ΑΠΟ 1/1/{year}",
            f"Days before {year}",
            f"({year}-01-01 - window_start).days",
        ],
        [
            f"ΑΡ. ΗΜΕΡΩΝ ΜΕΤΑ ΤΙΣ 31/12/{year}",
            f"Days after {year}",
            f"(window_end - {year}-12-31).days",
        ],
        [
            "ΚΑΤΑΓΡΑΦΟΜΕΝΗ ΠΕΡΙΟΔΟΣ",
            "Captured period days",
            "(window_end - window_start).days",
        ],
        ["ΑΡ. ΗΜΕΡΩΝ 2019", "Days in 2019", "Constant 365"],
        [
            "ΚΑΤΑΝΑΛΩΣΗ ΚΑΤΑΓΡΑΦΟΜΕΝΗΣ ΠΕΡ. KWH",
            "Captured consumption",
            "final_reading - initial_reading",
        ],
        [
            "ΜΕΣΗ ΚΑΤΑΝΑΛΩΣΗ/ΗΜ.",
            "Average daily consumption",
            "captured_kwh / captured_days",
        ],
        [
            f"ΚΑΤΑΝΑΛΩΣΗ {year} KWH",
            f"{year} consumption (interpolated)",
            "reading_at_year_end - reading_at_year_start",
        ],
        [
            f"ΚΑΤΑΝΑΛΩΣΗ ΗΜΕΡΩΝ ΠΡΙΝ ΤΗΣ 1.1.{year}",
            f"Consumption before {year}",
            "mean_per_day * days_before_year",
        ],
        [
            f"ΚΑΤΑΝΑΛΩΣΗ 1.1.{year}",
            f"Reading at {year}-01-01 (interpolated)",
            "Linear interpolation from window readings",
        ],
        [
            f"ΚΑΤΑΝΑΛΩΣΗ 1.1.{year}.1",
            f"Absolute reading at {year}-01-01",
            "abs(reading_at_year_01_01)",
        ],
        [
            f"ΚΑΤΑΝΑΛΩΣΗ 31.12.{year}",
            f"Reading at {year}-12-31 (interpolated)",
            "Linear interpolation from window readings",
        ],
        [
            "ΔΙΑΦΟΡΑ ΚΑΤΑΝΑΛΩΣΗΣ KWH",
            "Consumption difference",
            "Duplicate of consumption_2023",
        ],
        ["Unnamed: 25", "Sector classification", "High-level sector bucket"],
    ]

    # Create metadata worksheet
    metadata_ws = workbook.add_worksheet("_meta")

    # Write metadata
    for row_num, row in enumerate(metadata):
        for col_num, value in enumerate(row):
            metadata_ws.write(row_num, col_num, value)

    # Format header
    header_format = workbook.add_format({"bold": True, "bg_color": "#D3D3D3"})
    metadata_ws.set_row(0, None, header_format)

    # Set column widths
    metadata_ws.set_column(0, 0, 30)  # Column name
    metadata_ws.set_column(1, 1, 50)  # Description
    metadata_ws.set_column(2, 2, 60)  # Formula/Notes


TRANSFORM_CONSUMPTIONS_COLUMNS = [
    "ΑρΠαροχής",
    "ΑρΛογαριασμού",
    "ΗμΈκδοσης",
    "ΠερίοδοςΚατανάλωσης_Αρχή",
    "ΠερίοδοςΚατανάλωσης_Τέλος",
    "Ονοματεπώνυμο_Διεύθυνση",
    "Πόλη",
    "days_diff",
    "ΑρχικήΚατανάλωση",
    "ΠροηγούμενηΚατανάλωση",
    "ΑρχικήΛογαριασμού",
    "ΑρχικήΠροηγούμενηΛογαριασμού",
    "ΤελευταίαΚατανάλωση",
    "ΣυνολικήΚατανάλωση",
]


def transform_consumptions(df: pd.DataFrame) -> pd.DataFrame:
    """
    Transform DEI invoice data applying field selection based on date difference.

    Business Logic:
    - Calculate days_diff = ΗμΈκδοσης - ΠερίοδοςΚατανάλωσης_Αρχή
    - If |days_diff| > 60 days: use initial/previous readings
      (ΑρχικήΚατανάλωση, ΠροηγούμενηΚατανάλωση, ΑρχικήΛογαριασμού,
      ΑρχικήΠροηγούμενηΛογαριασμού)
    - If |days_diff| <= 60 days: use latest/total readings
      (ΤελευταίαΚατανάλωση, ΣυνολικήΚατανάλωση)
    - When a date is missing/invalid, days_diff is NaN and every condition field
      stays NaN.

    Args:
        df: Input DataFrame with DEI invoice data (Greek column headers)

    Returns:
        Transformed DataFrame with one row per record and the selected fields.
    """
    logger.info(f"Starting transform_consumptions with {len(df)} records")

    # Create a copy to avoid modifying the original
    result_df = df.copy()

    # Parse dates with robust Greek date handling
    result_df = _parse_greek_dates(result_df)

    # Calculate days_diff
    result_df["days_diff"] = _calculate_days_diff(result_df)

    # Apply fallback column mapping for alternative column names
    result_df = _apply_fallback_mapping(result_df)

    # Field selection based on the 60-day threshold
    result_df = _create_output_columns(result_df)

    # Ensure all expected columns exist, in the documented order
    for col in TRANSFORM_CONSUMPTIONS_COLUMNS:
        if col not in result_df.columns:
            result_df[col] = np.nan
    result_df = result_df[TRANSFORM_CONSUMPTIONS_COLUMNS]

    # Format dates as dd/mm/yyyy strings (missing dates become "")
    for col in ["ΗμΈκδοσης", "ΠερίοδοςΚατανάλωσης_Αρχή", "ΠερίοδοςΚατανάλωσης_Τέλος"]:
        result_df[col] = (
            pd.to_datetime(result_df[col], errors="coerce")
            .dt.strftime("%d/%m/%Y")
            .fillna("")
        )

    logger.info(f"Transform completed. Output shape: {result_df.shape}")
    return result_df


def _parse_greek_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Parse Greek dates with robust error handling."""

    result = _prepare_consumption_columns(df)
    for col in [
        "ΗμΈκδοσης",
        "ΠερίοδοςΚατανάλωσης_Αρχή",
        "ΠερίοδοςΚατανάλωσης_Τέλος",
    ]:
        if col in result.columns:
            result[col] = result[col].apply(_parse_date_flexible)
            invalid_dates = result[col].isna().sum()
            if invalid_dates > 0:
                logger.warning(f"Found {invalid_dates} invalid dates in column {col}")

    return result


def _calculate_days_diff(df: pd.DataFrame) -> pd.Series:
    """Calculate days difference between issue date and consumption period start."""

    # Check if required date columns exist
    if "ΗμΈκδοσης" not in df.columns or "ΠερίοδοςΚατανάλωσης_Αρχή" not in df.columns:
        logger.warning("Missing required date columns for days_diff calculation")
        return pd.Series([np.nan] * len(df), index=df.index)

    # Calculate difference in days
    days_diff = (df["ΗμΈκδοσης"] - df["ΠερίοδοςΚατανάλωσης_Αρχή"]).dt.days

    return days_diff


def _apply_fallback_mapping(df: pd.DataFrame) -> pd.DataFrame:
    """Apply fallback mapping for alternative column names."""

    fallback_mappings = {
        "Κατανάλωση_Τελευταία": ("Τελευταία", "latest"),
        "Κατανάλωση_Προηγούμενη": ("Προηγούμενη", "previous"),
        "Κατανάλωση_Σύνολο": ("ΣυνΩΧΒ", "ΣΩΧΒ", "Σύνολο"),
        "Κατανάλωση_Αρχική": ("ΑρχικήΚατανάλωση", "initial_consumption"),
        "Λογαριασμός_Αρχική": ("ΑρχικήΛογαριασμού",),
        "Λογαριασμός_Αρχική_Προηγούμενη": ("ΑρχικήΠροηγούμενηΛογαριασμού",),
    }

    for target_col, fallback_cols in fallback_mappings.items():
        if target_col in df.columns:
            continue
        source_col = _find_column(df, fallback_cols)
        if source_col is not None:
            df[target_col] = df[source_col]
            logger.info(f"Mapped {source_col} to {target_col}")

    for col in [
        "Κατανάλωση_Αρχική",
        "Κατανάλωση_Προηγούμενη",
        "Κατανάλωση_Τελευταία",
        "Κατανάλωση_Σύνολο",
        "Λογαριασμός_Αρχική",
        "Λογαριασμός_Αρχική_Προηγούμενη",
        "Τελευταία",
        "Προηγούμενη",
        "ΣυνΩΧΒ",
        "ΣΩΧΒ",
    ]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    for col in ["ΑρΠαροχής", "ΑρΛογαριασμού"]:
        if col in df.columns:
            df[col] = df[col].map(_format_identifier)

    return df


def _format_identifier(value) -> str:
    if pd.isna(value):
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _create_output_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Create output columns based on date difference logic."""

    # Initialize all output columns with NaN
    df["ΑρχικήΚατανάλωση"] = np.nan
    df["ΠροηγούμενηΚατανάλωση"] = np.nan
    df["ΑρχικήΛογαριασμού"] = np.nan
    df["ΑρχικήΠροηγούμενηΛογαριασμού"] = np.nan
    df["ΤελευταίαΚατανάλωση"] = np.nan
    df["ΣυνολικήΚατανάλωση"] = np.nan

    # Create mask for records where days_diff > 60
    high_diff_mask = df["days_diff"].abs() > 60

    # Create mask for records where days_diff <= 60 (including exactly 60)
    low_diff_mask = df["days_diff"].abs() <= 60

    # Apply logic for high difference (> 60 days) - use initial/previous values
    if high_diff_mask.any():
        # Map initial/previous consumption values
        if "Κατανάλωση_Αρχική" in df.columns:
            df.loc[high_diff_mask, "ΑρχικήΚατανάλωση"] = df.loc[
                high_diff_mask, "Κατανάλωση_Αρχική"
            ]

        if "Κατανάλωση_Προηγούμενη" in df.columns:
            df.loc[high_diff_mask, "ΠροηγούμενηΚατανάλωση"] = df.loc[
                high_diff_mask, "Κατανάλωση_Προηγούμενη"
            ]

        # Map initial/previous account values
        if "Λογαριασμός_Αρχική" in df.columns:
            df.loc[high_diff_mask, "ΑρχικήΛογαριασμού"] = df.loc[
                high_diff_mask, "Λογαριασμός_Αρχική"
            ]

        if "Λογαριασμός_Αρχική_Προηγούμενη" in df.columns:
            df.loc[high_diff_mask, "ΑρχικήΠροηγούμενηΛογαριασμού"] = df.loc[
                high_diff_mask, "Λογαριασμός_Αρχική_Προηγούμενη"
            ]

    # Apply logic for low difference (<= 60 days) - use latest/total values
    if low_diff_mask.any():
        # Map latest/total consumption values
        if "Κατανάλωση_Τελευταία" in df.columns:
            df.loc[low_diff_mask, "ΤελευταίαΚατανάλωση"] = df.loc[
                low_diff_mask, "Κατανάλωση_Τελευταία"
            ]

        if "Κατανάλωση_Σύνολο" in df.columns:
            df.loc[low_diff_mask, "ΣυνολικήΚατανάλωση"] = df.loc[
                low_diff_mask, "Κατανάλωση_Σύνολο"
            ]

    return df


def _format_output_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Format date columns as dd/mm/yyyy strings."""

    date_columns = [
        "ΗμΈκδοσης",
        "ΠερίοδοςΚατανάλωσης_Αρχή",
        "ΠερίοδοςΚατανάλωσης_Τέλος",
        "Περίοδος_Αρχή",
        "Περίοδος_Τέλος",
    ]

    for col in date_columns:
        if col in df.columns:
            # Convert to datetime if not already
            df[col] = pd.to_datetime(df[col], errors="coerce")
            # Format as dd/mm/yyyy string
            df[col] = df[col].dt.strftime("%d/%m/%Y")
            # Replace 'NaT' with empty string for missing dates
            df[col] = df[col].replace("NaT", "")

    return df


def save_transform_consumptions(
    df: pd.DataFrame, output_path: str = "./output/transform_consumptions.xlsx"
):
    """
    Save transformed consumption data to Excel file with enhanced formatting.

    Args:
        df: Transformed DataFrame
        output_path: Output file path
    """
    # Ensure output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    # Replace any remaining NaN values with empty strings
    df = df.fillna("")

    # Save to Excel with proper formatting
    with pd.ExcelWriter(output_path, engine="xlsxwriter") as writer:
        df.to_excel(writer, sheet_name="Μετρήσεις_Ανά_Περίοδο", index=False)

        # Get workbook and worksheet for formatting
        workbook = writer.book
        worksheet = writer.sheets["Μετρήσεις_Ανά_Περίοδο"]

        # Define formats
        header_format = workbook.add_format(
            {
                "bold": True,
                "text_wrap": True,
                "valign": "top",
                "border": 1,
                "bg_color": "#D3D3D3",
            }
        )

        summary_format = workbook.add_format(
            {"bold": True, "bg_color": "#FFFF99", "border": 1}
        )

        number_format = workbook.add_format({"num_format": "0.00"})
        date_format = workbook.add_format({"num_format": "dd/mm/yyyy"})

        # Apply header format
        for col_num, value in enumerate(df.columns.values):
            worksheet.write(0, col_num, value, header_format)

        # Apply special formatting to data rows
        for row_num in range(1, len(df) + 1):
            # Check if this is a summary row
            if "ΣΥΝΟΛΟ ΠΕΡΙΟΔΟΥ" in str(df.iloc[row_num - 1].get("ΑρΠαροχής", "")):
                # Apply summary formatting to the entire row
                for col_num in range(len(df.columns)):
                    value = df.iloc[row_num - 1].iloc[col_num]
                    worksheet.write(row_num, col_num, value, summary_format)
            else:
                # Apply normal formatting
                for col_num, column in enumerate(df.columns):
                    value = df.iloc[row_num - 1].iloc[col_num]

                    # Apply number formatting to numeric columns
                    if column in [
                        "Προηγούμενη_Μέτρηση",
                        "Τελευταία_Μέτρηση",
                        "Συνολική_Κατανάλωση",
                        "days_diff",
                    ]:
                        if (
                            value != ""
                            and str(value).replace(".", "").replace("-", "").isdigit()
                        ):
                            worksheet.write(
                                row_num, col_num, float(value), number_format
                            )
                        else:
                            worksheet.write(row_num, col_num, value)
                    # Apply date formatting to date columns
                    elif column in ["Περίοδος_Αρχή", "Περίοδος_Τέλος", "ΗμΈκδοσης"]:
                        worksheet.write(row_num, col_num, value, date_format)
                    else:
                        worksheet.write(row_num, col_num, value)

        # Freeze top row
        worksheet.freeze_panes(1, 0)

        # Set column widths
        column_widths = {
            "Περίοδος_Αρχή": 12,
            "Περίοδος_Τέλος": 12,
            "ΑρΠαροχής": 15,
            "ΑρΛογαριασμού": 15,
            "ΗμΈκδοσης": 12,
            "Ονοματεπώνυμο_Διεύθυνση": 30,
            "Πόλη": 15,
            "days_diff": 10,
            "Προηγούμενη_Μέτρηση": 15,
            "Τελευταία_Μέτρηση": 15,
            "Συνολική_Κατανάλωση": 15,
            "Κατηγορία_Τιμολογίου": 20,
            "Εκαθαριστικός": 12,
        }

        for col_num, column in enumerate(df.columns):
            width = column_widths.get(column, 15)
            worksheet.set_column(col_num, col_num, width)

    logger.info(f"Saved transformed data to {output_path}")
