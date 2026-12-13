from alembic import context

from app import models  # noqa: F401 - register both tables
from app.db import Base, engine


def migrate(**options):
    context.configure(target_metadata=Base.metadata, **options)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    migrate(dialect_name="postgresql", literal_binds=True)
elif "connection" in context.config.attributes:
    migrate(connection=context.config.attributes["connection"])
else:
    with engine.connect() as connection:
        migrate(connection=connection)
