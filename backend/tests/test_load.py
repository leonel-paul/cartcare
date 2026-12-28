"""Tests for the loader. None of them connects to a database."""

import pytest

from app.models import Base
from scripts import load


def test_every_store_table_is_loaded_after_the_tables_it_points_to():
    models = [*load.UPSERT_FILES.values(), *load.REPLACE_FILES.values()]
    tables = [model.__table__ for model in models]
    assert set(tables) == set(Base.metadata.tables.values())

    for position, table in enumerate(tables):
        for foreign_key in table.foreign_keys:
            assert foreign_key.column.table in tables[:position]


def test_rows_are_read_line_by_line(tmp_path):
    file = tmp_path / "rows.jsonl"
    file.write_text('{"id": 1, "name": "Café"}\n{"id": 2, "name": null}\n', encoding="utf-8")
    assert load.read_rows(file) == [{"id": 1, "name": "Café"}, {"id": 2, "name": None}]


def test_missing_or_empty_file_stops_the_load(tmp_path):
    with pytest.raises(SystemExit, match="Missing"):
        load.read_rows(tmp_path / "nope.jsonl")
    (tmp_path / "empty.jsonl").touch()
    with pytest.raises(SystemExit, match="is empty"):
        load.read_rows(tmp_path / "empty.jsonl")
