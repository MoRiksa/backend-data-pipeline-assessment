# Backend Developer Technical Assessment

This project builds a 3-service data pipeline:

- Flask mock API (`mock-server`) on port `5000`
- FastAPI ingestion service (`pipeline-service`) on port `8000`
- PostgreSQL (`postgres`) on port `5432`

Flow:

`Flask JSON API -> FastAPI ingest endpoint -> PostgreSQL -> FastAPI query endpoints`

Architecture flow (assessment format):

```text
Flask Mock API (5000)
        |
        v
FastAPI Pipeline (8000)
        |
        v
PostgreSQL (5432)
```

## Project Structure

```text
project-root/
|-- docker-compose.yml
|-- README.md
|-- mock-server/
|   |-- app.py
|   |-- data/customers.json
|   |-- Dockerfile
|   `-- requirements.txt
`-- pipeline-service/
    |-- main.py
    |-- database.py
    |-- settings.py
    |-- logging_config.py
    |-- models/customer.py
    |-- schemas/customer.py
    |-- services/ingestion.py
    |-- Dockerfile
    `-- requirements.txt
```

## Prerequisites

- Docker Desktop (running)
- Python 3.10+
- Git

## Run Services

```bash
docker-compose up -d --build
```

## Environment Setup

```bash
# Optional for local/non-docker runs
cp mock-server/.env.example mock-server/.env
cp pipeline-service/.env.example pipeline-service/.env
```

- Docker Compose already injects required env vars for the assessment flow.
- For local (without Docker), use the commented `localhost` overrides in `pipeline-service/.env.example`.

## API Endpoints

### Mock Server (Flask)

- `GET /api/health`
- `GET /api/customers?page=1&limit=10`
- `GET /api/customers/{id}`

Response format for paginated list:

```json
{
  "data": [],
  "total": 25,
  "page": 1,
  "limit": 10
}
```

### Pipeline Service (FastAPI)

- `GET /api/health`
- `POST /api/ingest`
- `GET /api/customers?page=1&limit=10`
- `GET /api/customers/{id}`

Ingest response:

```json
{
  "status": "success",
  "records_processed": 25
}
```

## Test Commands

```bash
# Flask mock data
curl "http://localhost:5000/api/customers?page=1&limit=5"

# Trigger ingestion Flask -> PostgreSQL
curl -X POST "http://localhost:8000/api/ingest"

# Query ingested data from PostgreSQL through FastAPI
curl "http://localhost:8000/api/customers?page=1&limit=5"
```

## Implementation Notes

- Mock server reads customer data from `mock-server/data/customers.json` (not hardcoded).
- Pagination is supported in Flask and FastAPI list endpoints.
- Missing customer IDs return `404`.
- FastAPI ingestion auto-fetches all pages from Flask.
- Data loading uses `dlt` with `merge` disposition for upsert behavior by `customer_id`.
- FastAPI responses use Pydantic schemas from `pipeline-service/schemas/customer.py`.
- Environment variables are centralized in `pipeline-service/settings.py` with `.env` support.
- Both services include request/process logging with configurable `LOG_LEVEL`.
