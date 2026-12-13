"""Create support requests and shared saved queries."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "support_requests",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("request_number", sa.String(32), nullable=False, unique=True),
        sa.Column("organization_name", sa.String(200), nullable=False),
        sa.Column("organization_type", sa.String(32), nullable=False),
        sa.Column("support_domain", sa.String(32), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("support_year", sa.SmallInteger(), nullable=False),
        sa.Column("requested_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("approved_amount", sa.Numeric(14, 2)),
        sa.Column("submitted_at", sa.Date(), nullable=False),
        sa.CheckConstraint(
            "organization_name <> '' AND organization_name !~ '^[[:space:]]|[[:space:]]$'",
            name="ck_organization_name",
        ),
        sa.CheckConstraint(
            "organization_type IN ('nonprofit','local_authority','association',"
            "'cultural_institution')",
            name="ck_organization_type",
        ),
        sa.CheckConstraint(
            "support_domain IN ('culture','sport','museums','libraries')",
            name="ck_support_domain",
        ),
        sa.CheckConstraint(
            "status IN ('submitted','under_review','approved','rejected')",
            name="ck_status",
        ),
        sa.CheckConstraint(
            "support_year BETWEEN 1000 AND 9999", name="ck_support_year"
        ),
        sa.CheckConstraint(
            "requested_amount > 0 AND requested_amount <> 'NaN'::numeric",
            name="ck_requested_amount",
        ),
        sa.CheckConstraint(
            "(status = 'approved' AND approved_amount IS NOT NULL "
            "AND approved_amount BETWEEN 0 AND requested_amount) OR "
            "(status <> 'approved' AND approved_amount IS NULL)",
            name="ck_approved_amount",
        ),
    )
    op.create_table(
        "saved_queries",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("filters", JSONB(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "name <> '' AND name !~ '^[[:space:]]|[[:space:]]$'",
            name="ck_query_name",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(filters) = 'object' AND "
            "(filters - ARRAY['organization_type','support_domain','status','support_year'])"
            " = '{}'::jsonb",
            name="ck_query_filters",
        ),
    )


def downgrade():
    op.drop_table("saved_queries")
    op.drop_table("support_requests")
