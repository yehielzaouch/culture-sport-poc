"""Opt-in smoke test against a running local stack."""

import os

import httpx
import pytest


@pytest.mark.skipif(
    not os.getenv("SMOKE_URL"), reason="Set SMOKE_URL to the API origin"
)
def test_live_stack():
    with httpx.Client(base_url=os.environ["SMOKE_URL"], trust_env=False) as client:
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        assert response.json()["database"] == "connected"
        assert client.get("/docs").status_code == 200
        paths = client.get("/openapi.json").json()["paths"]
        assert {
            "/api/v1/health",
            "/api/v1/ai/parse",
            "/api/v1/filter-options",
            "/api/v1/support-requests",
            "/api/v1/saved-queries",
            "/api/v1/saved-queries/{id}",
        } <= paths.keys()
        saved = client.get("/api/v1/saved-queries")
        assert saved.status_code == 200 and isinstance(saved.json(), list)
        options = client.get("/api/v1/filter-options")
        assert options.status_code == 200
        assert {2023, 2024, 2025} <= set(options.json()["support_years"])
        response = client.get(
            "/api/v1/support-requests",
            params={
                "organization_type": "nonprofit",
                "support_domain": "sport",
                "status": "approved",
                "support_year": 2025,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 8
        assert sorted(row["request_number"] for row in data["items"]) == [
            f"SUP-2025-{n:03}" for n in (1, 2, 3, 4, 5, 14, 27, 87)
        ]


@pytest.mark.skipif(
    os.getenv("SMART_SMOKE_PROVIDER") not in ("openai", "keyword"),
    reason="Only run against the explicitly selected local stack",
)
@pytest.mark.parametrize("proxy", [False, True])
def test_live_interpretation(proxy):
    origin = (
        os.getenv("SMOKE_UI_URL", "http://127.0.0.1:5173")
        if proxy
        else os.getenv("SMOKE_URL", "http://127.0.0.1:8000")
    )
    provider = os.environ["SMART_SMOKE_PROVIDER"]
    question = "הצג בקשות שאושרו לעמותות בספורט ב-2025"
    if proxy and provider == "openai":
        question = (
            "אילו בקשות של גופים ללא מטרות רווח אושרו בתחום הספורט לשנת התמיכה 2025?"
        )
    expected = {
        "organization_type": "nonprofit",
        "support_domain": "sport",
        "status": "approved",
        "support_year": 2025,
    }
    with httpx.Client(
        base_url=f"{origin}/api/v1/", trust_env=False, timeout=70
    ) as client:
        result = client.post("ai/parse", json={"question": question})
        assert result.status_code == 200
        assert result.json() == {
            "provider": provider,
            "filters": expected,
            "warnings": [],
        }
        manual = client.get("support-requests", params=expected).json()
        parsed = client.get("support-requests", params=result.json()["filters"]).json()
        assert parsed == manual and parsed["total"] == 8
        assert [r["request_number"] for r in parsed["items"]] == [
            f"SUP-2025-{n:03}" for n in (5, 14, 27, 3, 1, 4, 2, 87)
        ]
