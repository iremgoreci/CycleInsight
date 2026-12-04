"""Alembic environment for CycleInsight.

The connection comes from app.db.database, so Alembic and the API always use
the same DATABASE_URL (an environment variable overrides backend/.env).
"""

from logging.config import fileConfig

from alembic import context

import app.models  # noqa: F401  (registers every table on Base.metadata)
from app.db.database import DATABASE_URL, Base, engine

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

COMPARE_OPTIONS = {
    "compare_type": True,
    "compare_server_default": True,
}


def run_migrations_offline() -> None:
    """Emit SQL to stdout instead of running it (alembic ... --sql)."""
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        **COMPARE_OPTIONS,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    with engine.connect() as connection:
        database = connection.exec_driver_sql(
            "select current_database()"
        ).scalar()
        # Always show which database is being changed.
        print(f"[alembic] Target database: {database}")
        # The query above auto-began a transaction (SQLAlchemy 2.0). End it,
        # otherwise Alembic joins it, never commits, and every change is
        # silently rolled back when the connection closes.
        connection.commit()

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            **COMPARE_OPTIONS,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
