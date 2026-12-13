"""Read-only verification of the demo data in the running application."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import SupportRequest
from scripts.seed_data import generate_requests


def check_seed(session: Session) -> None:
    expected = {row["request_number"] for row in generate_requests()}
    present = set(
        session.scalars(
            select(SupportRequest.request_number).where(
                SupportRequest.request_number.in_(expected)
            )
        )
    )
    if present != expected:
        raise RuntimeError(f"Missing {len(expected - present)} demo references")

    matches = session.scalars(
        select(SupportRequest.request_number)
        .filter_by(
            organization_type="nonprofit",
            support_domain="sport",
            status="approved",
            support_year=2025,
        )
        .where(SupportRequest.request_number.in_(expected))
    ).all()
    if sorted(matches) != [f"SUP-2025-{n:03}" for n in (1, 2, 3, 4, 5, 14, 27, 87)]:
        raise RuntimeError("Unexpected demo references for the official criteria")
    print(f"Verified {len(present)} demo references and {len(matches)} matches.")


if __name__ == "__main__":
    with SessionLocal() as session:
        check_seed(session)
