from collections import Counter
from decimal import Decimal

import pytest

from app.enums import OrganizationType, RequestStatus, SupportDomain
from app.models import SavedQuery
from scripts.seed_data import generate_requests


def test_seed_data():
    rows = generate_requests()
    assert rows == generate_requests()
    assert len({r["request_number"] for r in rows}) == len(rows) == 300
    assert Counter(r["support_year"] for r in rows) == {2023: 100, 2024: 100, 2025: 100}
    for year in (2023, 2024, 2025):
        cohort = [r for r in rows if r["support_year"] == year]
        assert {r["organization_type"] for r in cohort} == set(OrganizationType)
        assert {r["support_domain"] for r in cohort} == set(SupportDomain)
        assert {r["status"] for r in cohort} == set(RequestStatus)
    for row in rows:
        assert any("א" <= c <= "ת" for c in row["organization_name"])
        assert row["support_year"] - row["submitted_at"].year in (0, 1)
        assert isinstance(row["requested_amount"], Decimal)
        assert row["requested_amount"] > 0
        if row["status"] == "approved":
            assert 0 <= row["approved_amount"] <= row["requested_amount"]
        else:
            assert row["approved_amount"] is None


def test_official_example_and_empty_combination():
    rows = generate_requests()
    approved = [
        r["request_number"]
        for r in rows
        if r["organization_type"] == "nonprofit"
        and r["support_domain"] == "sport"
        and r["status"] == "approved"
        and r["support_year"] == 2025
    ]
    assert approved == [f"SUP-2025-{n:03}" for n in (1, 2, 3, 4, 5, 14, 27, 87)]
    assert not any(
        r["organization_type"] == "nonprofit"
        and r["support_domain"] == "libraries"
        and r["status"] == "rejected"
        and r["support_year"] == 2025
        for r in rows
    )


def test_normalized_search():
    query = SavedQuery(
        name="  ספורט  ", filters={"status": "approved", "support_year": None}
    )
    assert query.name == "ספורט"
    assert query.filters == {"status": "approved"}


@pytest.mark.parametrize("name", ["", " \t", "א" * 101])
def test_invalid_name(name):
    with pytest.raises(ValueError):
        SavedQuery(name=name, filters={})


@pytest.mark.parametrize(
    "filters",
    [
        [],
        {"status": "other"},
        {"page": 1},
        {"sort_by": "id"},
        {"question": "ספורט"},
        {"support_year": 999},
        {"support_year": 10000},
        {"support_year": "2025"},
        {"organization_type": "unknown"},
        {"support_domain": "unknown"},
    ],
)
def test_invalid_criteria(filters):
    with pytest.raises(ValueError):
        SavedQuery(name="ספורט", filters=filters)
