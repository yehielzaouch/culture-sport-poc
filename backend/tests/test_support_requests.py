"""Exercise the same HTTP contract locally and against isolated PostgreSQL."""

from unittest.mock import Mock

import pytest
from sqlalchemy.exc import OperationalError

from app.db import get_session
from app.main import app
from app.schemas.support_request import SearchQuery
from app.services.support_requests import SupportRequestService
from scripts.seed_data import generate_requests

SEARCH = "/api/v1/support-requests"
OPTIONS = "/api/v1/filter-options"
OFFICIAL = {
    "organization_type": "nonprofit",
    "support_domain": "sport",
    "status": "approved",
    "support_year": 2025,
}
ROWS = generate_requests()
pytestmark = pytest.mark.anyio


async def test_docs(client):
    docs = await client.get("/docs")
    assert docs.status_code == 200 and "/openapi.json" in docs.text
    paths = (await client.get("/openapi.json")).json()["paths"]
    for path in (SEARCH, OPTIONS):
        assert set(paths[path]["get"]["responses"]) == {"200", "422", "500", "503"}
    assert {p["name"] for p in paths[SEARCH]["get"]["parameters"]} == set(
        SearchQuery.model_fields
    )


async def test_options(client):
    assert (await client.get(OPTIONS)).json() == {
        "organization_types": [
            "nonprofit",
            "local_authority",
            "association",
            "cultural_institution",
        ],
        "support_domains": ["culture", "sport", "museums", "libraries"],
        "statuses": ["submitted", "under_review", "approved", "rejected"],
        "support_years": [2025, 2024, 2023],
    }
    assert (await client.get(OPTIONS, params={"extra": 1})).status_code == 422


@pytest.mark.parametrize(
    "filters",
    [
        {},
        *({k: v} for k, v in OFFICIAL.items()),
        {"support_year": 2023, "status": "submitted"},
        {
            "organization_type": "association",
            "support_domain": "culture",
            "status": "under_review",
        },
        OFFICIAL,
        OFFICIAL | {"support_domain": "libraries"},
        {"support_year": 2030},
    ],
)
async def test_filters(client, filters):
    matches = [row for row in ROWS if all(row[k] == v for k, v in filters.items())]
    matches.reverse()
    matches.sort(key=lambda r: r["submitted_at"], reverse=True)
    response = await client.get(SEARCH, params=filters)
    assert response.status_code == 200
    data = response.json()
    items = data.pop("items")
    assert data == {
        "total": len(matches),
        "page": 1,
        "page_size": 20,
        "total_pages": (len(matches) + 19) // 20,
    }
    assert [r["request_number"] for r in items] == [
        r["request_number"] for r in matches[:20]
    ]
    for item, row in zip(items, matches[:20], strict=True):
        assert item.pop("id") > 0
        assert item == row | {
            "submitted_at": row["submitted_at"].isoformat(),
            "requested_amount": f"{row['requested_amount']:.2f}",
            "approved_amount": None
            if row["approved_amount"] is None
            else f"{row['approved_amount']:.2f}",
        }
    if filters == OFFICIAL:
        assert sorted(r["request_number"] for r in items) == [
            f"SUP-2025-{i:03}" for i in (1, 2, 3, 4, 5, 14, 27, 87)
        ]


@pytest.mark.parametrize(
    "field", ["support_year", "submitted_at", "requested_amount", "request_number"]
)
@pytest.mark.parametrize("direction", ["asc", "desc"])
async def test_order_and_pages(client, field, direction):
    # Preserve descending identity order for ties in either direction.
    expected = list(reversed(ROWS))
    expected.sort(key=lambda r: r[field], reverse=direction == "desc")
    numbers = []
    for page in range(1, 5):
        data = (
            await client.get(
                SEARCH,
                params={
                    "sort_by": field,
                    "sort_order": direction,
                    "page_size": 100,
                    "page": page,
                },
            )
        ).json()
        assert data["total"] == 300 and data["total_pages"] == 3
        assert data["page"] == page and data["page_size"] == 100
        assert len(data["items"]) == (100 if page <= 3 else 0)
        numbers.extend(r["request_number"] for r in data["items"])
    assert numbers == [r["request_number"] for r in expected]


async def test_filtered_last_page(client):
    data = (
        await client.get(SEARCH, params=OFFICIAL | {"page_size": 3, "page": 3})
    ).json()
    assert data["total"] == 8 and data["total_pages"] == 3 and len(data["items"]) == 2


@pytest.mark.parametrize(
    "query",
    [
        "organization_type=bad",
        "support_domain=bad",
        "status=",
        "support_year=999",
        "support_year=02025",
        "support_year=10000",
        "support_year=2025.0",
        "page=0",
        "page=-1",
        "page=1.5",
        "page_size=0",
        "page_size=101",
        "sort_by=id",
        "sort_by=request_number%20DESC",
        "sort_order=ASC",
        "unknown=1",
        "status=approved&status=rejected",
        "page=1&page=2",
    ],
)
async def test_invalid_parameters(client, query):
    response = await client.get(f"{SEARCH}?{query}")
    assert response.status_code == 422
    assert "א" <= response.json()["detail"][0] <= "ת"


@pytest.mark.parametrize("path", [SEARCH, OPTIONS])
@pytest.mark.parametrize(
    "error,code",
    [
        (OperationalError(None, None, Exception("private")), 503),
        (RuntimeError("private"), 500),
    ],
)
async def test_safe_errors(client, path, error, code, monkeypatch):
    def fail():
        raise error

    monkeypatch.setitem(app.dependency_overrides, get_session, fail)
    response = await client.get(path)
    assert response.status_code == code
    assert "private" not in response.text and response.json()["detail"]


def test_service_uses_database_years():
    repository = Mock()
    repository.years.return_value = [2031]
    assert SupportRequestService(repository).options().support_years == [2031]
