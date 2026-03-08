import json
import logging
from typing import Any

from flask import Flask, jsonify, request

from config import settings

app = Flask(__name__)
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def load_customers() -> list[dict[str, Any]]:
    with settings.data_file.open("r", encoding="utf-8") as file:
        customers = json.load(file)
    return customers


def parse_pagination() -> tuple[int, int]:
    try:
        page = int(request.args.get("page", 1))
        limit = int(request.args.get("limit", 10))
    except ValueError:
        return -1, -1

    if page < 1 or limit < 1:
        return -1, -1
    return page, limit


@app.get("/api/health")
def health_check():
    logger.debug("Health check requested")
    return jsonify({"status": "healthy"})


@app.get("/api/customers")
def get_customers():
    page, limit = parse_pagination()
    if page == -1:
        logger.warning(
            "Invalid pagination params page=%s limit=%s",
            request.args.get("page"),
            request.args.get("limit"),
        )
        return jsonify({"error": "Invalid page or limit"}), 400

    customers = load_customers()
    total = len(customers)
    start = (page - 1) * limit
    end = start + limit
    paginated_data = customers[start:end]
    logger.info("Served customers page=%s limit=%s rows=%s", page, limit, len(paginated_data))

    return jsonify(
        {
            "data": paginated_data,
            "total": total,
            "page": page,
            "limit": limit,
        }
    )


@app.get("/api/customers/<customer_id>")
def get_customer_by_id(customer_id: str):
    customers = load_customers()
    customer = next(
        (item for item in customers if str(item.get("customer_id")) == customer_id), None
    )
    if customer is None:
        logger.warning("Customer not found customer_id=%s", customer_id)
        return jsonify({"error": "Customer not found"}), 404
    logger.info("Served customer customer_id=%s", customer_id)
    return jsonify({"data": customer})


if __name__ == "__main__":
    app.run(host=settings.flask_host, port=settings.flask_port)
