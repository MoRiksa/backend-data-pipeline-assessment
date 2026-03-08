import logging
import time

import requests
from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from logging_config import configure_logging
from models.customer import Customer
from schemas.customer import (
    CustomerDetailResponse,
    HealthResponse,
    IngestResponse,
    PaginatedCustomersResponse,
)
from services.ingestion import ingest_customers
from settings import get_settings

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)

app = FastAPI(title=settings.app_name)


def wait_for_database() -> None:
    last_error = None
    for attempt in range(1, settings.db_wait_max_retries + 1):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Database connection established")
            return
        except Exception as exc:
            last_error = exc
            logger.warning(
                "Database not ready (attempt %s/%s): %s",
                attempt,
                settings.db_wait_max_retries,
                exc,
            )
            time.sleep(settings.db_wait_delay_seconds)
    raise RuntimeError(f"Database is not ready: {last_error}")


@app.on_event("startup")
def startup_event():
    wait_for_database()
    Base.metadata.create_all(bind=engine)
    logger.info("Database schema ensured")


@app.get("/api/health", response_model=HealthResponse)
def health_check():
    return {"status": "healthy"}


@app.post("/api/ingest", response_model=IngestResponse)
def run_ingestion():
    try:
        processed = ingest_customers()
        logger.info("Ingestion endpoint processed records=%s", processed)
        return {"status": "success", "records_processed": processed}
    except (requests.RequestException, ValueError) as exc:
        logger.exception("Upstream ingestion error")
        raise HTTPException(status_code=502, detail=f"Upstream error: {exc}") from exc
    except Exception as exc:
        logger.exception("Unhandled ingestion error")
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}") from exc


@app.get("/api/customers", response_model=PaginatedCustomersResponse)
def get_customers(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1),
    db: Session = Depends(get_db),
):
    total = db.query(func.count(Customer.customer_id)).scalar() or 0
    customers = (
        db.query(Customer)
        .order_by(Customer.customer_id)
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    logger.info("Fetched customers page=%s limit=%s rows=%s", page, limit, len(customers))
    return {
        "data": [customer.to_dict() for customer in customers],
        "total": total,
        "page": page,
        "limit": limit,
    }


@app.get("/api/customers/{customer_id}", response_model=CustomerDetailResponse)
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    customer = (
        db.query(Customer).filter(Customer.customer_id == str(customer_id).strip()).first()
    )
    if customer is None:
        logger.warning("Customer not found customer_id=%s", customer_id)
        raise HTTPException(status_code=404, detail="Customer not found")
    logger.info("Fetched customer customer_id=%s", customer_id)
    return {"data": customer.to_dict()}
