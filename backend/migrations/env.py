"""Alembic runs this file for every command. It says which database and which tables to use."""

from logging.config import fileConfig

from alembic import context

from app.config import settings
from app.db import engine
from app.models import Base

if context.config.config_file_name is not None:
    fileConfig(context.config.config_file_name)

# The tables that should exist. Autogenerate compares these with the database.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Print the SQL without connecting to the database (alembic upgrade head --sql)."""
    context.configure(
        url=settings.sqlalchemy_database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Connect to the database from .env and run the migrations."""
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
