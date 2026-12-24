# CartCare

An AI customer-support agent for an Indian e-commerce store. Customers chat with it about orders, products and policies; it answers from real data using **RAG** and **takes actions** (track, cancel, return, refund, escalate) through a tool-calling agent, with guardrails enforced in code and human approval for risky actions. Support staff get a dashboard to approve refunds, handle tickets and inspect every step the agent took.

> 🚧 **Work in progress** — being built over 3 weeks. See the [roadmap](docs/ROADMAP.md) for the plan and progress.

## Planned features

- **Hybrid RAG** over store policies, FAQs, ~2k products and their reviews (real Amazon India data plus labelled synthetic additions) — pgvector + Postgres full-text search merged with reciprocal rank fusion, with citations.
- **Tool-calling agent written from scratch** (no agent framework) — Pydantic-validated tools, customer confirmation before actions, and a ₹2,000 refund approval queue.
- **Multi-provider LLM router** — Gemini → Groq → OpenRouter with retries and automatic fallback, all on free tiers.
- **Evaluation suite** — retrieval hit rate / MRR, agent scenario tests and prompt-injection tests, compared across providers.
- **Full stack** — FastAPI with streaming (SSE) and a React + Vite + TypeScript frontend.

## Tech stack

| Layer | Choice |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy, Pydantic |
| Database | Postgres + pgvector on [Neon](https://neon.tech) |
| Embeddings | `BAAI/bge-small-en-v1.5` (local, CPU) |
| LLMs | Gemini Flash (primary), Groq (fallback), OpenRouter (optional) |
| Frontend | React, Vite, TypeScript, Tailwind, shadcn/ui, TanStack Query |
| Tooling | uv, Ruff |
| Deploy | Vercel (frontend), Render (backend), Neon (database) |

## Repository layout

```
cartcare/
├─ backend/    FastAPI service, RAG pipeline, agent, scripts (notebooks/ is exploration only, not needed to run)
├─ data/       raw/ holds downloaded datasets (git-ignored); synthetic/ holds generated products and reviews
└─ docs/       Design, roadmap, decision records, learning log
```

## Getting started

Prerequisites: [uv](https://docs.astral.sh/uv/), a Postgres database with pgvector (e.g. a free [Neon](https://neon.tech) project) and a [Kaggle API token](https://www.kaggle.com/settings).

```bash
git clone git@github.com:leonel-paul/cartcare.git
cd cartcare/backend
cp .env.example .env          # set DATABASE_URL
uv sync
./scripts/download_data.sh    # raw datasets → data/raw/
uv run fastapi dev app/main.py
```

Then open http://127.0.0.1:8000/docs. Full backend instructions: [`backend/README.md`](backend/README.md).

## Documentation

- [Design](docs/DESIGN.md) — architecture, data, RAG, agent, API, UI, evaluation
- [Roadmap](docs/ROADMAP.md) — 3-week day-by-day plan
- [Decision records](docs/decisions/) — key technical choices and why
- [Learning log](docs/LEARNINGS.md) — notes written along the way

## Data sources

| Dataset | License | Used for |
|---|---|---|
| [Amazon Sales Dataset](https://www.kaggle.com/datasets/karkavelrajaj/amazon-sales-dataset) (Amazon India) | CC BY-NC-SA 4.0 | Products and their reviews |
| [E-Commerce Sales Dataset](https://www.kaggle.com/datasets/thedevastator/unlock-profits-with-e-commerce-sales-data) (Amazon Sale Report) | Other | Aggregate order patterns only |

Raw data is downloaded from the sources above and never committed. Non-English reviews are filtered out at ingest.

**What is synthetic:** extra products and reviews in [`data/synthetic/`](data/synthetic/) are written by an LLM, use fictional brand names and are tagged `source = synthetic` everywhere they are stored. Customers and orders are generated to match aggregate Amazon India order patterns — no real customer data is used. Derived and synthetic product data is shared under CC BY-NC-SA 4.0, following the source dataset. See [decision 0002](docs/decisions/0002-datasets.md).
