"""Tests for the health endpoints. None of them connects to a real database."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


def test_health_works_without_a_database():
    response = client.get("/health")
    assert response.status_code == 200


def test_unreachable_database_returns_503():
    # conftest.py points DATABASE_URL at an address where no database is running.
    response = client.get("/health/db")
    assert response.status_code == 503
    assert response.json() == {"database": "unreachable"}


@pytest.mark.parametrize(
    ("has_pgvector", "applied_migration", "expected_status", "expected_body"),
    [
        (1, main.LATEST_MIGRATION, 200, {"pgvector": "ok", "migrations": "ok"}),
        (None, main.LATEST_MIGRATION, 503, {"pgvector": "missing", "migrations": "ok"}),
        (1, "an_older_one", 503, {"pgvector": "ok", "migrations": "out of date"}),
        (1, None, 503, {"pgvector": "ok", "migrations": "out of date"}),  # none applied yet
    ],
)
def test_db_health(monkeypatch, has_pgvector, applied_migration, expected_status, expected_body):
    # Replace the database with fakes that give the answers we want to test.
    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value.scalar.return_value = has_pgvector
    migration_context = MagicMock()
    migration_context.configure.return_value.get_current_revision.return_value = applied_migration
    monkeypatch.setattr(main, "engine", engine)
    monkeypatch.setattr(main, "MigrationContext", migration_context)

    response = client.get("/health/db")

    assert response.status_code == expected_status
    assert response.json() == {"database": "ok", **expected_body}
