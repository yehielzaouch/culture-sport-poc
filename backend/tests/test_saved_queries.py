from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.models import SavedQuery, SupportRequest
from app.repositories.saved_queries import SavedQueryRepository
from scripts.seed import seed

pytestmark = pytest.mark.anyio
SAVED = "/api/v1/saved-queries"
SEARCH = "/api/v1/support-requests"
FILTERS = {
    "organization_type": "nonprofit",
    "support_domain": "sport",
    "status": "approved",
    "support_year": 2025,
}
BODY = {"name": "בקשות ספורט", "filters": FILTERS}


async def test_contract(client):
    paths = (await client.get("/openapi.json")).json()["paths"]
    assert "201" in paths[SAVED]["post"]["responses"]
    assert "200" in paths[SAVED]["get"]["responses"]
    delete = paths[SAVED + "/{id}"]["delete"]
    assert {"204", "404", "422"} <= delete["responses"].keys()
    assert delete["parameters"][0]["schema"]["format"] == "uuid"
    assert "content" not in delete["responses"]["204"]


async def test_create_replay_and_delete(client, search_db):
    assert (await client.get(SAVED)).json() == []
    response = await client.post(SAVED, json=BODY | {"name": "  בקשות ספורט  "})
    assert response.status_code == 201
    saved = response.json()
    assert set(saved) == {"id", "name", "created_at", "filters"}
    assert saved["name"] == BODY["name"] and saved["filters"] == FILTERS
    assert UUID(saved["id"]).version == 4
    timestamp = datetime.fromisoformat(saved["created_at"])
    if search_db.dialect.name == "postgresql":
        assert timestamp.tzinfo is not None
        search_db.dispose()
        with Session(search_db) as session, session.begin():
            assert seed(session) == 0

    assert (await client.get(SAVED)).json() == [saved]
    original = (await client.get(SEARCH, params=FILTERS)).json()
    assert original["total"] == 8
    assert (await client.get(SEARCH, params=saved["filters"])).json() == original

    # Change one isolated fixture row to prove that replay reads current data.
    ref = SupportRequest.request_number == "SUP-2025-001"
    with search_db.begin() as connection:
        connection.execute(update(SupportRequest).where(ref).values(support_year=2024))
    try:
        filters = (await client.get(SAVED)).json()[0]["filters"]
        assert (await client.get(SEARCH, params=filters)).json()["total"] == 7
    finally:
        with search_db.begin() as connection:
            connection.execute(
                update(SupportRequest).where(ref).values(support_year=2025)
            )

    path = f"{SAVED}/{saved['id']}"
    deleted = await client.delete(path)
    assert deleted.status_code == 204 and deleted.content == b""
    assert (await client.delete(path)).status_code == 404
    assert (await client.get(SAVED)).json() == []
    assert (await client.get(SEARCH, params=FILTERS)).json() == original


async def test_duplicates_order_and_active_keys(client, search_db):
    ids = []
    for filters in [{}, {"support_year": None, "status": "approved"}, FILTERS]:
        result = await client.post(SAVED, json={"name": "א" * 100, "filters": filters})
        assert result.status_code == 201
        ids.append(UUID(result.json()["id"]))
    assert len(set(ids)) == 3
    now = datetime.now(UTC)
    with Session(search_db) as session, session.begin():
        for index, key in enumerate(ids):
            row = session.get(SavedQuery, key)
            row.created_at = now - timedelta(days=int(index == 0))
        assert session.get(SavedQuery, ids[1]).filters == {"status": "approved"}

    rows = (await client.get(SAVED)).json()
    assert [UUID(r["id"]) for r in rows] == sorted(ids[1:], reverse=True) + ids[:1]
    assert rows[-1]["filters"] == {}
    for key in ids:
        assert (await client.delete(f"{SAVED}/{key}")).status_code == 204


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"filters": {}},
        {"name": "שם"},
        BODY | {"name": " \t "},
        BODY | {"name": "א" * 101},
        BODY | {"name": "a\x00b"},
        BODY | {"name": 1},
        BODY | {"question": "טקסט"},
        BODY | {"filters": []},
        BODY | {"filters": None},
        *[
            BODY | {"filters": {key: 1}}
            for key in (
                "page",
                "page_size",
                "sort_by",
                "sort_order",
                "items",
                "question",
                "unknown",
            )
        ],
        BODY | {"filters": {"support_year": "2025"}},
        BODY | {"filters": {"support_year": 999}},
        BODY | {"filters": {"status": "unknown"}},
        BODY | {"filters": {"organization_type": "unknown"}},
        BODY | {"filters": {"support_domain": "unknown"}},
    ],
)
async def test_invalid_body(client, payload):
    response = await client.post(SAVED, json=payload)
    assert response.status_code == 422
    assert "א" <= response.json()["detail"][0] <= "ת"
    assert (await client.get(SAVED)).json() == []


async def test_bad_or_missing_id(client):
    assert (await client.delete(f"{SAVED}/invalid")).status_code == 422
    assert (await client.delete(f"{SAVED}/{uuid4()}")).status_code == 404


async def test_rollback_after_flush(client, monkeypatch, search_db):
    add = SavedQueryRepository.add

    def fail(self, name, filters):
        add(self, name, filters)
        raise OperationalError(None, None, Exception("private"))

    monkeypatch.setattr(SavedQueryRepository, "add", fail)
    response = await client.post(SAVED, json=BODY)
    assert response.status_code == 503 and "private" not in response.text
    with Session(search_db) as session:
        assert session.scalar(select(SavedQuery)) is None
