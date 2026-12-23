# CartCare backend

FastAPI service for the CartCare support agent.

## Setup

Requires [uv](https://docs.astral.sh/uv/).

```bash
cp .env.example .env   # then fill in real values
uv sync
uv run fastapi dev app/main.py
```

- API: http://127.0.0.1:8000
- Interactive docs: http://127.0.0.1:8000/docs
