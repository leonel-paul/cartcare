# CartCare

An AI customer-support agent for an Indian e-commerce store. Customers chat with it about orders, products and policies; it answers from real data using **RAG** and **takes actions** (track, cancel, return, refund, escalate) through a tool-calling agent, with guardrails enforced in code and human approval for risky actions. Support staff get a dashboard to approve refunds, handle tickets and inspect every step the agent took.

> 🚧 Work in progress — built over 3 weeks. See the [roadmap](docs/ROADMAP.md).

## Highlights (planned)

- **Hybrid RAG** over policies, FAQs, ~20k Flipkart products and their reviews (pgvector + Postgres full-text search, merged with reciprocal rank fusion), with citations.
- **Tool-calling agent written from scratch** — no framework — with Pydantic-validated tools, customer confirmation for actions, and a ₹2,000 refund approval queue.
- **Multi-provider LLM router** (Gemini → Groq → OpenRouter) with retries and automatic fallback, all on free tiers.
- **Evaluation suite**: retrieval hit rate/MRR, agent scenario tests, prompt-injection tests, compared across providers.
- **Full-stack**: FastAPI + SSE streaming backend, React + Vite + TypeScript frontend.

## Tech stack

| Layer | Choice |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy, Alembic, Pydantic |
| Database | Postgres + pgvector (Neon) |
| Embeddings | `BAAI/bge-small-en-v1.5` (local, CPU) |
| LLMs | Gemini Flash (primary), Groq (fallback), OpenRouter (optional) |
| Frontend | React, Vite, TypeScript, Tailwind, shadcn/ui, TanStack Query, Recharts |
| Deploy | Vercel (frontend), Render (backend), Neon (database) |

## Docs

- [Design](docs/DESIGN.md) — architecture, data, RAG, agent, API, UI, evaluation
- [Roadmap](docs/ROADMAP.md) — 3-week day-by-day plan
- [Learnings](docs/LEARNINGS.md) — what I learned along the way
- [Decisions](docs/decisions/) — short records of key technical choices

## Data

Product catalog and reviews come from public Flipkart datasets; non-English reviews are filtered out at ingest. Customers and orders are generated to match real Amazon India order patterns (Kaggle "Amazon Sale Report"). No real customer data is used.
