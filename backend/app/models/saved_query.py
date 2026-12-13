from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, validates

from app.db import Base
from app.schemas.filters import SearchFilters


class SavedQuery(Base):
    __tablename__ = "saved_queries"
    __table_args__ = (
        CheckConstraint(
            "name <> '' AND name !~ '^[[:space:]]|[[:space:]]$'",
            name="ck_query_name",
        ),
        CheckConstraint(
            "jsonb_typeof(filters) = 'object' AND "
            "(filters - ARRAY['organization_type','support_domain','status','support_year'])"
            " = '{}'::jsonb",
            name="ck_query_filters",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(100))
    filters: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    @validates("name")
    def validate_name(self, key: str, value: str) -> str:
        value = value.strip()
        if not 1 <= len(value) <= 100:
            raise ValueError("Expected 1 to 100 characters")
        return value

    @validates("filters")
    def validate_filters(self, key: str, value: dict) -> dict:
        return SearchFilters.model_validate(value).model_dump(
            mode="json", exclude_none=True
        )
