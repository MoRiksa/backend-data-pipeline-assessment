from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    status: str


class IngestResponse(BaseModel):
    status: str
    records_processed: int = Field(ge=0)


class CustomerResponse(BaseModel):
    customer_id: str
    first_name: str
    last_name: str
    email: str
    phone: str | None = None
    address: str | None = None
    date_of_birth: date | None = None
    account_balance: float | None = None
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class CustomerDetailResponse(BaseModel):
    data: CustomerResponse


class PaginatedCustomersResponse(BaseModel):
    data: list[CustomerResponse]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    limit: int = Field(ge=1)
