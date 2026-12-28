"""Load the prepared data files into the database.

Reads   data/processed/*.jsonl
Writes  the seven store tables, in the database that DATABASE_URL in .env points to

- products, reviews: upsert. New rows are added and existing ones are updated.
- all other tables: every row is deleted, then the rows from the file are inserted.

Everything happens in one transaction: if any step fails, the database stays as it was.

Run from backend/:  uv run python -m scripts.load
"""

import json
from pathlib import Path

from sqlalchemy import Connection, delete, func, insert, select
from sqlalchemy.dialects import postgresql

from app.db import engine
from app.models import (
    Base,
    Customer,
    Order,
    OrderItem,
    Product,
    Review,
    ServiceablePincode,
    TrackingEvent,
)

PROCESSED_DIR = Path(__file__).resolve().parents[2] / "data" / "processed"

# Which file fills which table. The order matters because of the foreign keys: a product must
# exist before its reviews, and a customer before their orders.
UPSERT_FILES = {
    "products.jsonl": Product,
    "reviews.jsonl": Review,
}
REPLACE_FILES = {
    "pincodes.jsonl": ServiceablePincode,
    "customers.jsonl": Customer,
    "orders.jsonl": Order,
    "order_items.jsonl": OrderItem,
    "tracking_events.jsonl": TrackingEvent,
}
# Tables where the database numbers new rows itself (1, 2, 3, ...).
NUMBERED_TABLES = [Customer, Order, TrackingEvent]


def read_rows(path: Path) -> list[dict]:
    """Read a .jsonl file: one row per line."""
    if not path.exists():
        raise SystemExit(f"Missing {path}. See scripts/README.md for how to create it.")
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    if not rows:
        raise SystemExit(f"{path} is empty. Nothing was loaded.")
    return rows


def upsert_rows(conn: Connection, model: type[Base], rows: list[dict]) -> None:
    """Insert the rows. If an ID already exists, update that row instead."""
    statement = postgresql.insert(model)
    # "excluded" is Postgres's name for the new row that could not be inserted.
    new_values = {name: statement.excluded[name] for name in rows[0] if name != "id"}
    conn.execute(statement.on_conflict_do_update(index_elements=["id"], set_=new_values), rows)


def replace_tables(conn: Connection, data: dict[type[Base], list[dict]]) -> None:
    """Empty the tables, then fill them again."""
    # Delete in the opposite order: an order cannot go while its items still point to it.
    for model in reversed(data):
        conn.execute(delete(model))
    for model, rows in data.items():
        conn.execute(insert(model), rows)


def update_numbering(conn: Connection) -> None:
    """Make the next new row continue after the highest ID.

    Our rows come with their own IDs, which Postgres does not count. Without this, the next
    new customer would get ID 1, which is already taken.
    """
    for model in NUMBERED_TABLES:
        counter = func.pg_get_serial_sequence(model.__tablename__, "id")
        highest_id = select(func.max(model.id)).scalar_subquery()
        conn.execute(select(func.setval(counter, highest_id)))


def print_report(conn: Connection, data: dict[type[Base], list[dict]]) -> None:
    """Compare the number of rows in each file with its table."""
    print(f"\n{'Table':<22} {'In file':>8} {'In table':>9}")
    for model, rows in data.items():
        in_table = conn.scalar(select(func.count()).select_from(model))
        # An upsert never deletes, so rows that are no longer in the file stay in the table.
        note = "" if in_table == len(rows) else "  <- the table has rows that are not in the file"
        print(f"{model.__tablename__:<22} {len(rows):>8} {in_table:>9}{note}")
    print(f"\nNewest order: {conn.scalar(select(func.max(Order.placed_at))):%d %B %Y}")


def main() -> None:
    # Read every file first, so that a missing one is noticed before the database is touched.
    upserts = {model: read_rows(PROCESSED_DIR / name) for name, model in UPSERT_FILES.items()}
    replacements = {model: read_rows(PROCESSED_DIR / name) for name, model in REPLACE_FILES.items()}

    print(f"Loading into {engine.url.host} ...")
    # begin() saves everything at the end of the block, or undoes everything after an error.
    with engine.begin() as conn:
        for model, rows in upserts.items():
            upsert_rows(conn, model, rows)
        replace_tables(conn, replacements)
        update_numbering(conn)

    with engine.connect() as conn:
        print_report(conn, upserts | replacements)


if __name__ == "__main__":
    main()
