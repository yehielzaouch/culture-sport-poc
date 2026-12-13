"""PostgreSQL-only tests. All writes target a newly created test schema."""

from collections import Counter
from uuid import UUID, uuid4

import pytest
from sqlalchemy import func, insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import SavedQuery, SupportRequest
from scripts.check_seed import check_seed
from scripts.seed import seed
from scripts.seed_data import generate_requests


def test_migration_seed_and_persistence(database):
    with Session(database) as session, session.begin():
        assert seed(session) == 300
        assert not session.scalar(select(func.count()).select_from(SavedQuery))
        query = SavedQuery(name="ספורט", filters={"support_domain": "sport"})
        session.add_all([query, SavedQuery(name="ספורט", filters={})])
        session.flush()
        assert isinstance(query.id, UUID) and query.created_at.tzinfo is not None
        saved_id = query.id
        session.execute(
            update(SupportRequest)
            .filter_by(request_number="SUP-2023-001")
            .values(organization_name="עמותת בדיקה")
        )

    database.dispose()
    with Session(database) as session, session.begin():
        assert seed(session) == 0
        check_seed(session)
        assert session.get(SavedQuery, saved_id).filters == {"support_domain": "sport"}
        assert session.scalar(select(func.count()).select_from(SavedQuery)) == 2
        requests = session.scalars(select(SupportRequest)).all()
        assert len(requests) == len({r.request_number for r in requests}) == 300
        assert Counter(r.support_year for r in requests) == {
            2023: 100,
            2024: 100,
            2025: 100,
        }
        first = next(r for r in requests if r.request_number == "SUP-2023-001")
        assert first.organization_name == "עמותת בדיקה"
        matches = session.scalars(
            select(SupportRequest.request_number)
            .filter_by(
                organization_type="nonprofit",
                support_domain="sport",
                status="approved",
                support_year=2025,
            )
            .order_by(SupportRequest.request_number)
        ).all()
        assert matches == [f"SUP-2025-{n:03}" for n in (1, 2, 3, 4, 5, 14, 27, 87)]


@pytest.mark.parametrize(
    "changes",
    [
        {"organization_name": " "},
        {"organization_name": " שם"},
        {"organization_type": "bad"},
        {"support_domain": "bad"},
        {"status": "bad", "approved_amount": None},
        {"support_year": 999},
        {"support_year": 10000},
        {"requested_amount": 0, "approved_amount": 0},
        {"requested_amount": "NaN"},
        {"approved_amount": None},
        {"approved_amount": -1},
        {"approved_amount": 1000001},
        {"status": "submitted"},
        {"submitted_at": None},
    ],
)
def test_request_constraints(database, changes):
    row = generate_requests()[200] | {"request_number": "INVALID"} | changes
    with database.connect() as connection, pytest.raises(IntegrityError) as error:
        connection.execute(insert(SupportRequest).values(row))
    assert error.value.orig.sqlstate in ("23514", "23502")
    if "requested_amount" in changes:
        assert error.value.orig.diag.constraint_name == "ck_requested_amount"


@pytest.mark.parametrize("amount", [0, 100])
def test_approved_amount_boundaries(database, amount):
    row = generate_requests()[200] | {
        "request_number": "BOUNDARY",
        "requested_amount": 100,
        "approved_amount": amount,
    }
    with database.connect() as connection:
        connection.execute(insert(SupportRequest).values(row))


def test_unique_reference(database):
    row = generate_requests()[0] | {"request_number": "DUPLICATE"}
    with database.connect() as connection:
        connection.execute(insert(SupportRequest).values(row))
        with pytest.raises(IntegrityError) as error:
            connection.execute(insert(SupportRequest).values(row))
        assert error.value.orig.sqlstate == "23505"


@pytest.mark.parametrize(
    "name,filters",
    [("", {}), ("\t", {}), ("שם", []), ("שם", {"page": 1}), ("שם", None)],
)
def test_saved_constraints(database, name, filters):
    with database.connect() as connection, pytest.raises(IntegrityError) as error:
        connection.execute(
            insert(SavedQuery).values(id=uuid4(), name=name, filters=filters)
        )
    assert error.value.orig.sqlstate == "23514"
