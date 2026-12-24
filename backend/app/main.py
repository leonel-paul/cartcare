import logging

from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from fastapi import FastAPI, status
from fastapi.responses import JSONResponse
from sqlalchemy import Connection, text
from sqlalchemy.exc import SQLAlchemyError

from app.config import BACKEND_DIR
from app.db import engine

logger = logging.getLogger(__name__)

# ID of the newest file in migrations/versions/, the version the database should be on.
LATEST_MIGRATION = ScriptDirectory(BACKEND_DIR / "migrations").get_current_head()

app = FastAPI(title="CartCare API")


def check_database(conn: Connection) -> dict[str, str]:
    """Check what the app needs from the database. Every value is 'ok' when it is ready."""
    has_pgvector = conn.scalar(text("SELECT 1 FROM pg_extension WHERE extname = 'vector'"))
    applied_migration = MigrationContext.configure(conn).get_current_revision()
    return {
        "database": "ok",
        "pgvector": "ok" if has_pgvector else "missing",
        "migrations": "ok" if applied_migration == LATEST_MIGRATION else "out of date",
    }


@app.get("/health")
def get_health():
    """Liveness check used by the hosting platform."""
    return JSONResponse(status_code=status.HTTP_200_OK, content={"status": "ok"})


@app.get("/health/db")
def get_db_health():
    """Readiness check: the database answers, pgvector is on and migrations are up to date."""
    try:
        with engine.connect() as conn:
            checks = check_database(conn)
    except SQLAlchemyError:
        logger.exception("Database health check failed")
        checks = {"database": "unreachable"}

    ready = all(result == "ok" for result in checks.values())
    if not ready:
        logger.warning("Database is not ready: %s", checks)
    return JSONResponse(
        status_code=status.HTTP_200_OK if ready else status.HTTP_503_SERVICE_UNAVAILABLE,
        content=checks,
    )
