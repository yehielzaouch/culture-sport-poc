from pydantic import BaseModel, ConfigDict, Field

from app.enums import OrganizationType, RequestStatus, SupportDomain


class SearchFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    organization_type: OrganizationType | None = None
    support_domain: SupportDomain | None = None
    status: RequestStatus | None = None
    support_year: int | None = Field(default=None, ge=1000, le=9999, strict=True)
