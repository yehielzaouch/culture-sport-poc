from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

from app.enums import OrganizationType, RequestStatus, SupportDomain
from app.schemas.filters import SearchFilters


class SortField(StrEnum):
    SUBMITTED_AT = "submitted_at"
    SUPPORT_YEAR = "support_year"
    REQUEST_NUMBER = "request_number"
    REQUESTED_AMOUNT = "requested_amount"


class SearchQuery(SearchFilters):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    sort_by: SortField = SortField.SUBMITTED_AT
    sort_order: Literal["asc", "desc"] = "desc"

    @field_validator("support_year", "page", "page_size", mode="before")
    @classmethod
    def parse_query_integer(cls, value, info: ValidationInfo):
        if isinstance(value, str):
            if info.field_name == "support_year" and len(value) != 4:
                raise ValueError("Expected a four-digit year")
            if not value.isascii() or not value.isdecimal():
                raise ValueError("Expected decimal digits")
            return int(value)
        return value


class FilterOptions(BaseModel):
    organization_types: list[OrganizationType]
    support_domains: list[SupportDomain]
    statuses: list[RequestStatus]
    support_years: list[int]


class RequestItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    request_number: str
    organization_name: str
    organization_type: OrganizationType
    support_domain: SupportDomain
    status: RequestStatus
    support_year: int
    requested_amount: Decimal
    approved_amount: Decimal | None
    submitted_at: date


class RequestPage(BaseModel):
    items: list[RequestItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class ErrorResponse(BaseModel):
    detail: str
