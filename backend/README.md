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

## Run

```bash
uv run fastapi dev app/main.py
```

| URL | Description |
|---|---|
| http://127.0.0.1:8000/docs | Interactive API docs |
| http://127.0.0.1:8000/health | Liveness check |
| http://127.0.0.1:8000/health/db | Database readiness check |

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
│  └─ db.py        SQLAlchemy engine
├─ notebooks/      Data exploration only; not needed to run the project
├─ scripts/        Command-line scripts (data download, cleaning)
└─ tests/          Tests for the cleaning rules
```

`notebooks/01_explore.ipynb` was used to try things out and get to know the raw datasets. Nothing in the app or the data pipeline depends on it. The conclusions are in [decision 0002](../docs/decisions/0002-datasets.md).
