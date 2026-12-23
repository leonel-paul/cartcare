import logging

from fastapi import FastAPI, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db import engine

logger = logging.getLogger(__name__)

app = FastAPI(title="CartCare API")


@app.get("/health")
def get_health():
    """Liveness check used by the hosting platform."""
    return JSONResponse(status_code=status.HTTP_200_OK, content={"status": "ok"})


@app.get("/health/db")
def get_db_health():
    """Readiness check: confirms the database answers a trivial query."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.exception("Database health check failed")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"database": "unreachable"},
        )
    return JSONResponse(status_code=status.HTTP_200_OK, content={"database": "ok"})
