import pytest
from fastapi import HTTPException
from sqlalchemy.exc import OperationalError

from app.api.health import health
from app.main import app


def test_ready(monkeypatch):
    monkeypatch.setattr("app.api.health.check_database", lambda: None)
    assert health() == {"status": "ok", "database": "connected"}


def test_unavailable(monkeypatch):
    def fail():
        raise OperationalError(None, None, Exception("private connection details"))

    monkeypatch.setattr("app.api.health.check_database", fail)
    with pytest.raises(HTTPException) as error:
        health()
    assert error.value.status_code == 503
    assert error.value.detail == "Database unavailable"


def test_docs():
    assert app.docs_url == "/docs"
    route = app.openapi()["paths"]["/api/v1/health"]["get"]
    assert {"200", "503"} <= route["responses"].keys()
