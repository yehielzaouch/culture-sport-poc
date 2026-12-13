"""Insert only missing demo requests in one transaction."""

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import SupportRequest
from scripts.seed_data import generate_requests


def seed(session: Session) -> int:
    statement = (
        insert(SupportRequest)
        .values(generate_requests())
        .on_conflict_do_nothing(index_elements=["request_number"])
        .returning(SupportRequest.request_number)
    )
    return len(session.scalars(statement).all())


if __name__ == "__main__":
    with SessionLocal.begin() as session:
        inserted = seed(session)
    print(f"Inserted {inserted} demo requests.")
