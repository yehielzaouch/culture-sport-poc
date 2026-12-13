import os
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import Column, MetaData, Table, create_engine, insert
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from sqlalchemy.schema import CreateSchema, DropSchema

from app.db import get_session
from app.main import app
from app.models import SupportRequest
from scripts.seed import seed
from scripts.seed_data import generate_requests


@pytest.fixture(scope="module")
def database():
    """Migrate only a private schema created for this test run."""
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL for PostgreSQL integration tests")

    from alembic import command
    from alembic.config import Config

    schema = f"test_{uuid4().hex}"
    engine = create_engine(url, connect_args={"options": f"-csearch_path={schema}"})
    with engine.begin() as connection:
        connection.execute(CreateSchema(schema))
    try:
        config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        with engine.begin() as connection:
            assert (
                connection.exec_driver_sql("SELECT current_schema()").scalar_one()
                == schema
            )
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
            command.upgrade(config, "head")
        yield engine
    finally:
        with engine.begin() as connection:
            connection.execute(DropSchema(schema, cascade=True))
        engine.dispose()


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="module")
def search_db(request):
    if os.getenv("TEST_DATABASE_URL"):
        engine = request.getfixturevalue("database")
        with Session(engine) as session, session.begin():
            assert seed(session) == 300
        yield engine
        return

    # The offline fixture mirrors column types. PostgreSQL tests cover constraints.
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    table = Table(
        "support_requests",
        MetaData(),
        *(Column(col.name, col.type) for col in SupportRequest.__table__.columns),
    )
    table.create(engine)
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TABLE saved_queries (id CHAR(32) PRIMARY KEY, name TEXT NOT NULL, "
            "filters JSON NOT NULL, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)"
        )
        connection.execute(
            insert(table),
            [dict(row, id=i) for i, row in enumerate(generate_requests(), 1)],
        )
    yield engine
    engine.dispose()


@pytest.fixture(scope="module")
async def client(search_db):
    def session_override():
        with Session(search_db) as session:
            yield session

    app.dependency_overrides[get_session] = session_override
    try:
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_session)
