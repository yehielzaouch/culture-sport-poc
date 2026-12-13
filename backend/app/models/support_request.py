from datetime import date
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Enum,
    Identity,
    Numeric,
    SmallInteger,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.enums import OrganizationType, RequestStatus, SupportDomain


def code(enum_type, name):
    return Enum(
        enum_type,
        values_callable=lambda members: [member.value for member in members],
        native_enum=False,
        length=32,
        create_constraint=True,
        name=name,
    )


class SupportRequest(Base):
    __tablename__ = "support_requests"
    __table_args__ = (
        CheckConstraint(
            "organization_name <> '' AND organization_name !~ '^[[:space:]]|[[:space:]]$'",
            name="ck_organization_name",
        ),
        CheckConstraint("support_year BETWEEN 1000 AND 9999", name="ck_support_year"),
        CheckConstraint(
            "requested_amount > 0 AND requested_amount <> 'NaN'::numeric",
            name="ck_requested_amount",
        ),
        CheckConstraint(
            "(status = 'approved' AND approved_amount IS NOT NULL "
            "AND approved_amount BETWEEN 0 AND requested_amount) OR "
            "(status <> 'approved' AND approved_amount IS NULL)",
            name="ck_approved_amount",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    request_number: Mapped[str] = mapped_column(String(32), unique=True)
    organization_name: Mapped[str] = mapped_column(String(200))
    organization_type: Mapped[OrganizationType] = mapped_column(
        code(OrganizationType, "ck_organization_type")
    )
    support_domain: Mapped[SupportDomain] = mapped_column(
        code(SupportDomain, "ck_support_domain")
    )
    status: Mapped[RequestStatus] = mapped_column(code(RequestStatus, "ck_status"))
    support_year: Mapped[int] = mapped_column(SmallInteger)
    requested_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    approved_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    submitted_at: Mapped[date]
