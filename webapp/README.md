# DEI Extractor Web Application

The web application has two services:

- `frontend/`: Next.js React interface
- `webapp/server/`: FastAPI backend and transformation endpoints

## Local development

Install the Python dependencies:

```bash
python -m pip install -r webapp/requirements.txt
```

Start the API from the repository root:

```bash
uvicorn webapp.server.main:app --reload --port 8000
```

Start the frontend in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`.

The frontend uses `frontend/.env.local` to call the API at `http://localhost:8000/api` during local development.

## API

- `GET /healthz` checks service and OCR availability.
- `POST /api/jobs/` processes PDF or ZIP uploads.
- `POST /api/transform/consumptions` transforms DEI consumption data from XLSX or CSV.
- `POST /api/transform/` creates the final phase-one dataset from an XLSX file.

The consumption transform accepts slash, dot, or dash dates, normalizes common header variants, and reads the first non-empty Excel worksheet.

## Production deployment

The production topology is in `ops/`:

```bash
docker compose -f ops/docker-compose.yml up --build
```

Caddy proxies the frontend and API. The API is available directly on port `8000` in local development.

## Verification

From the repository root:

```bash
pytest
```

From `frontend/`:

```bash
npm run lint
npm run build
npm test
```
