from collections.abc import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


engine = create_engine(
    settings.database_url.get_secret_value(),
    pool_pre_ping=True,
    pool_timeout=3,
    connect_args={"connect_timeout": 3},
)
SessionLocal = sessionmaker(engine)


def get_session() -> Iterator[Session]:
    """The caller owns write transactions via session.begin()."""
    with SessionLocal() as session:
        yield session


def check_database() -> None:
    with engine.connect() as connection:
        connection.execute(text("SELECT 1")).scalar_one()
