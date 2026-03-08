import logging
import os
from datetime import date, datetime
from decimal import Decimal
from typing import Any

import requests
from sqlalchemy.dialects.postgresql import insert

from database import SessionLocal
from models.customer import Customer
from settings import get_settings

try:
    import dlt
except Exception:  # pragma: no cover
    dlt = None

settings = get_settings()
logger = logging.getLogger(__name__)


def _fetch_page(page: int, limit: int) -> dict[str, Any]:
    response = requests.get(
        f"{settings.mock_server_url.rstrip('/')}/api/customers",
        params={"page": page, "limit": limit},
        timeout=settings.request_timeout_seconds,
    )
    response.raise_for_status()
    payload = response.json()
    if "data" not in payload:
        raise ValueError("Invalid response format from mock server")
    return payload


def fetch_all_customers() -> list[dict[str, Any]]:
    customers: list[dict[str, Any]] = []
    page = 1
    total = None

    while True:
        payload = _fetch_page(page=page, limit=settings.source_page_size)
        page_data = payload.get("data", [])
        if total is None:
            total = payload.get("total")

        if not page_data:
            break

        customers.extend(page_data)
        logger.info("Fetched page=%s count=%s", page, len(page_data))

        if total is not None and len(customers) >= int(total):
            break
        page += 1

    return customers


def _parse_date(value: Any) -> date | None:
    if value in (None, ""):
        return None
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def _parse_datetime(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _normalize_customer(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "customer_id": str(record.get("customer_id", "")).strip(),
        "first_name": str(record.get("first_name", "")).strip(),
        "last_name": str(record.get("last_name", "")).strip(),
        "email": str(record.get("email", "")).strip(),
        "phone": record.get("phone"),
        "address": record.get("address"),
        "date_of_birth": _parse_date(record.get("date_of_birth")),
        "account_balance": (
            Decimal(str(record.get("account_balance")))
            if record.get("account_balance") is not None
            else None
        ),
        "created_at": _parse_datetime(record.get("created_at")),
    }


def _upsert_with_sqlalchemy(records: list[dict[str, Any]]) -> None:
    db = SessionLocal()
    try:
        for idx in range(0, len(records), 200):
            batch = records[idx : idx + 200]
            stmt = insert(Customer).values(batch)
            update_columns = {
                column.name: getattr(stmt.excluded, column.name)
                for column in Customer.__table__.columns
                if column.name != "customer_id"
            }
            stmt = stmt.on_conflict_do_update(
                index_elements=["customer_id"],
                set_=update_columns,
            )
            db.execute(stmt)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def ingest_customers() -> int:
    logger.info("Starting customer ingestion from mock server")
    customers = fetch_all_customers()
    if not customers:
        logger.info("No customers received from source")
        return 0

    normalized = [_normalize_customer(customer) for customer in customers]
    if dlt is not None:
        if not settings.database_url:
            raise RuntimeError("DATABASE_URL is not configured")

        os.environ["DESTINATION__POSTGRES__CREDENTIALS"] = settings.database_url
        try:
            pipeline = dlt.pipeline(
                pipeline_name="customer_ingestion_pipeline",
                destination="postgres",
                dataset_name="public",
            )
            customer_resource = dlt.resource(
                normalized,
                name="customers",
                primary_key="customer_id",
                write_disposition="merge",
            )
            pipeline.run(customer_resource)
            logger.info("Ingestion completed via dlt for %s records", len(normalized))
            return len(normalized)
        except Exception:
            # Keep ingestion endpoint reliable if dlt merge fails at runtime.
            logger.exception("dlt ingestion failed, falling back to SQLAlchemy upsert")
            _upsert_with_sqlalchemy(normalized)
            logger.info(
                "Ingestion completed via SQLAlchemy fallback for %s records",
                len(normalized),
            )
            return len(normalized)

    _upsert_with_sqlalchemy(normalized)
    logger.info(
        "Ingestion completed via SQLAlchemy (dlt unavailable) for %s records",
        len(normalized),
    )
    return len(normalized)
