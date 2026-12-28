# CartCare backend

FastAPI service for the CartCare support agent: API, RAG pipeline, agent and tools.

## Requirements

- [uv](https://docs.astral.sh/uv/) — installs Python 3.12 and all dependencies
- A Postgres database with the [pgvector](https://github.com/pgvector/pgvector) extension (we use [Neon](https://neon.tech))

## Setup

```bash
cd backend
cp .env.example .env   # fill in DATABASE_URL
uv sync                # create .venv and install dependencies
```

Enable pgvector once per database (e.g. in the Neon SQL Editor):

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

Create the tables:

```bash
uv run alembic upgrade head
```

## Run

```bash
uv run fastapi dev app/main.py
```

| URL | Description |
|---|---|
| http://127.0.0.1:8000/docs | Interactive API docs |
| http://127.0.0.1:8000/health | Liveness check |
| http://127.0.0.1:8000/health/db | Database readiness check: it answers, pgvector is on, migrations are up to date |

## Database tables

The tables are defined as Python classes in [`app/models.py`](app/models.py). [Alembic](https://alembic.sqlalchemy.org/) compares those classes with the database and writes a **migration**: a file in `migrations/versions/` that contains the changes. Tables are never created by hand in Neon.

| Table | One row is |
|---|---|
| `products` | A product in the store |
| `reviews` | A review, or one product's block of real reviews |
| `customers` | A customer |
| `orders` | An order placed by a customer |
| `order_items` | A product in an order, with the price paid |
| `tracking_events` | A step in an order's delivery |
| `serviceable_pincodes` | A pincode the store delivers to |

### Changing a table

1. Edit `app/models.py`.
2. Create a migration:

   ```bash
   uv run alembic revision --autogenerate -m "add colour to products"
   ```

3. Read the new file in `migrations/versions/`. Alembic can miss things, such as renamed columns or changed `CHECK` rules, so correct it if needed.
4. Apply it:

   ```bash
   uv run alembic upgrade head
   ```

5. Commit the migration together with `app/models.py`.

### Useful commands

| Command | What it does |
|---|---|
| `uv run alembic current` | Shows which migration the database is on |
| `uv run alembic history` | Lists all migrations |
| `uv run alembic check` | Reports whether `app/models.py` has changes without a migration |
| `uv run alembic upgrade head --sql` | Prints the SQL without running it |
| `uv run alembic downgrade -1` | Undoes the last migration. **This can delete tables and their data.** |

### Rules

- Do not edit a migration that has already been applied. Create a new one instead.
- Write `CHECK` rules in `__table_args__`. Alembic leaves them out of the migration when they are inside `mapped_column()`.
- The database address comes from `.env`. Never put it in `alembic.ini`, which is committed.

## Data

```bash
./scripts/download_data.sh
```

See [`scripts/README.md`](scripts/README.md) for prerequisites and the datasets it downloads.

## Development

```bash
uv run ruff format .        # format
uv run ruff check --fix .   # lint
uv run pytest               # run the tests
```

## Layout

```
backend/
├─ app/
│  ├─ main.py      FastAPI app and routes
│  ├─ config.py    Settings loaded from environment / .env
│  ├─ db.py        SQLAlchemy engine
│  └─ models.py    Database tables
├─ migrations/     Alembic migrations (database changes, in order)
├─ notebooks/      Data exploration only; not needed to run the project
├─ scripts/        Command-line scripts (data download, cleaning, generation, loading)
└─ tests/          Tests for the data scripts and health checks
```

`notebooks/01_explore.ipynb` was used to try things out and get to know the raw datasets. Nothing in the app or the data pipeline depends on it. The conclusions are in [decision 0002](../docs/decisions/0002-datasets.md).
