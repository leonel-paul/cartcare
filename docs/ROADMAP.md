# CartCare — 3-Week Roadmap

18 build days + 3 buffer days. Each day: **Learn → Build → Done when → Commit**. Tick the boxes as you go.

**Who writes what:** you write the AI core (RAG, LLM router, agent, tools, evals), the SQL and the frontend. Items tagged **[Claude]** are boilerplate Claude writes and you review.

**Daily rhythm**

1. Learn (30–60 min): read/watch the links, ask Claude to explain anything unclear.
2. Build: write the code yourself; ask for hints before asking for code.
3. Test: at least one test or a manual check you can repeat.
4. Commit + push (small commits, see [conventions](#commit-conventions)).
5. Add 3–5 lines to [LEARNINGS.md](LEARNINGS.md).

---

## Week 1 — Data, RAG and LLM basics

Goal by Sunday: `python -m scripts.ask "can I return earphones after 10 days?"` prints a grounded answer with citations, using Gemini or Groq.

### Day 1 — Setup
- **Learn:** `uv` basics (projects, `uv add`, `uv run`); environment variables and `.env`; what Postgres + pgvector are.
- **Build:**
  - [ ] Create accounts: Kaggle, Google AI Studio (Gemini key), Groq, Neon
  - [ ] Install `uv`; `uv init backend` with Python 3.12
  - [ ] FastAPI "hello" app with `GET /health`; run it with `uv run fastapi dev`
  - [ ] Create Neon project; run `CREATE EXTENSION vector;`
  - [ ] `app/config.py` with pydantic-settings reading `.env`; commit `.env.example`
  - [ ] `GET /health/db` that runs `SELECT 1` against Neon
- **Done when:** `/health/db` returns ok.
- **Commits:** `chore: scaffold backend with uv and FastAPI`, `feat(db): connect to Neon and add db health check`

### Day 2 — Explore the datasets
- **Learn:** pandas basics (`read_csv`, `head`, `info`, `value_counts`, `groupby`), Jupyter or VS Code notebooks.
- **Build:**
  - [x] Download Amazon India products + reviews and the Amazon Sale Report into `data/raw/` (check each license). Flipkart files dropped, see [0002](decisions/0002-datasets.md)
  - [x] Notebook `notebooks/01_explore.ipynb`: columns, nulls, categories, price ranges, review lengths
  - [x] Note the order-status mix, payment mix and city distribution from the Amazon report (these drive the generator)
  - [x] Write `docs/decisions/0002-datasets.md` (which files, why, licenses)
- **Done when:** you can describe each dataset's columns and problems from memory.
- **Commits:** `docs: record dataset choice`, `chore: add exploration notebook`

### Day 3 — Clean, filter and model the data
- **Learn:** SQL table design, primary/foreign keys, indexes; SQLAlchemy 2.0 models; Alembic migrations; regex basics.
- **Build:**
  - [x] SQLAlchemy models + first Alembic migration for the store tables in the schema in [DESIGN §3.2](DESIGN.md#32-schema-draft)
  - [x] **[Claude]** `scripts/clean_products.py`: normalize price/MRP, split features, map categories, read warranties, assign return windows per category
  - [x] **[Claude]** `scripts/clean_reviews.py`: link, Indian-script, Hinglish and short-review filters, **printed report**
  - [x] **[Claude]** Synthetic products + reviews in `data/synthetic/`, in batches (you review each batch)
  - [x] **[Claude]** Unit tests for the review filter (pytest) with hand-picked English / Hindi / Hinglish examples
  - [x] **[Claude]** Extend `/health/db`: verify the pgvector extension exists and migrations are up to date
- **Done when:** clean files exist in `data/processed/` and the filter report looks sensible.
- **Commits:** `feat(db): add schema and initial migration`, `feat(data): clean products`, `feat(data): filter non-English reviews`, `test: review language filter`

### Day 4 — Generate orders and load everything
- **Learn:** Faker; bulk inserts (`COPY` / `executemany`); idempotent scripts.
- **Build:**
  - [x] **[Claude]** `scripts/generate_store_data.py`: customers, pincodes, orders, items, tracking events matching the Day 2 stats (you review and tweak)
  - [x] Seed a few hand-crafted **demo personas** (late COD order, delivered phone within return window, unshipped order, high-value refund case)
  - [x] `scripts/load.py`: load products, reviews and generated data into Neon
  - [x] Write 5 SQL queries by hand to sanity-check (orders per status, late orders, avg order value)
- **Done when:** row counts match and the persona orders look right.
- **Commits:** `feat(data): generate customers and orders`, `feat(data): load datasets into Postgres`

### Day 5 — Policies, chunking and embeddings
- **Learn:** what embeddings are; cosine similarity; chunk size trade-offs; sentence-transformers.
- **Build:**
  - [ ] Write ~10 policy pages in `data/policies/` (returns, refunds COD/UPI/card, cancellation, shipping, warranty, replacement, escalation) + ~40 FAQ pairs
  - [ ] `app/rag/chunking.py`: chunkers per source type
  - [ ] `app/rag/embedder.py`: load `bge-small-en-v1.5`, embed in batches
  - [ ] `scripts/embed.py`: chunk + embed + insert into `chunks` (with `tsv` column), HNSW index on `embedding`
- **Done when:** `chunks` is populated and a query like `ORDER BY embedding <=> :q LIMIT 5` returns sensible rows.
- **Commits:** `docs(data): add store policies and FAQ`, `feat(rag): chunk and embed sources into pgvector`

### Day 6 — Hybrid search + retrieval eval
- **Learn:** Postgres full-text search (`to_tsvector`, `websearch_to_tsquery`, `ts_rank`); Reciprocal Rank Fusion; hit@k and MRR.
- **Build:**
  - [ ] `app/rag/retriever.py`: `vector_search`, `keyword_search`, `hybrid_search` (RRF), filters by `source_type`
  - [ ] `scripts/search.py "query"` CLI that prints ranked chunks
  - [ ] `evals/retrieval.jsonl`: 25 questions with the expected chunk id
  - [ ] `evals/run_retrieval.py`: hit@5 and MRR for vector vs keyword vs hybrid
- **Done when:** you have a small table showing hybrid ≥ each alone (if not, investigate why — that's a learning).
- **Commits:** `feat(rag): hybrid search with RRF`, `test(eval): retrieval benchmark`

### Day 7 — LLM basics + router + RAG answer
- **Learn:** chat API format (messages, roles, tokens, temperature, max_tokens); streaming; HTTP 429 and backoff. Read the OpenAI-compatible docs for Gemini and Groq.
- **Build:**
  - [ ] `app/llm/router.py`: `LLMRouter` with ordered providers, retries with backoff, fallback, simple circuit breaker, per-call logging
  - [ ] Tests for the router using a fake provider that returns 429
  - [ ] `scripts/ask.py`: retrieve → prompt with context → answer with `[1]`-style citations
- **Done when:** the Week 1 goal command works, and it still works with the Gemini key removed (falls back to Groq).
- **Commits:** `feat(llm): provider router with fallback`, `test(llm): router fallback on rate limit`, `feat(rag): grounded answers with citations`
- **Wrap-up:** update LEARNINGS, tag `v0.1-week1`, optional LinkedIn post.

---

## Week 2 — Agent and API

Goal by Sunday: from `curl` (or a CLI), a demo customer can ask "where's my order?", get a streamed answer, confirm a refund, and staff can approve it.

### Day 8 — Tool calling + first agent loop
- **Learn:** how tool/function calling works (tool schemas, `tool_calls`, tool result messages); the agent loop pattern. Watch "Build an AI Agent from Scratch" (see Resources).
- **Build:**
  - [ ] `app/tools/base.py`: a `Tool` abstraction (name, description, Pydantic args model, `run(ctx, args)`), auto-generate JSON schema
  - [ ] First tool: `get_my_orders` (customer id from `ctx`, not args)
  - [ ] `app/agent/loop.py`: messages → LLM → tool calls → results → repeat (max 5)
  - [ ] `scripts/chat.py --customer <id>`: terminal chat
- **Done when:** "what are my orders?" triggers the tool and answers correctly.
- **Commits:** `feat(agent): tool abstraction`, `feat(agent): agent loop with get_my_orders`

### Day 9 — Read tools + system prompt
- **Learn:** prompt design for agents (role, rules, when to use which tool, citing, refusing); handling validation errors.
- **Build:**
  - [ ] Tools: `get_order_details`, `track_shipment`, `search_help`, `search_products`, `get_product_info`, `check_pincode`
  - [ ] Ownership check helper used by every order tool
  - [ ] Validation errors returned to the model as tool results (so it can retry)
  - [ ] `app/agent/prompts.py`: system prompt v1
- **Done when:** 10 manual questions across orders/products/policies give correct, cited answers.
- **Commits:** one commit per tool group, e.g. `feat(tools): order and tracking tools`, `feat(tools): help and product search tools`

### Day 10 — Action tools + guardrails
- **Learn:** human-in-the-loop patterns; why rules belong in code; pytest fixtures.
- **Build:**
  - [ ] `check_return_eligibility` (pure function over order + policy rules — easy to unit test)
  - [ ] `request_return_or_refund`, `cancel_order`, `escalate_to_human` → create `pending_actions`, don't execute
  - [ ] `execute_action(action_id)`: re-checks eligibility, applies ₹2,000 rule (→ `refunds.status = pending`), COD vs prepaid refund method
  - [ ] Unit tests: eligibility rules, ownership, limit bypass attempts
- **Done when:** all guardrail tests pass, and a refund only happens after confirmation.
- **Commits:** `feat(tools): return eligibility rules`, `feat(tools): action tools with confirmation`, `test(tools): guardrails`

### Day 11 — Memory, tracing, scenario evals
- **Learn:** conversation memory windows; tracing/observability basics.
- **Build:**
  - [ ] Persist `conversations`, `messages`, `agent_steps` (provider, tokens, latency)
  - [ ] Load last ~10 messages for context
  - [ ] `evals/scenarios.yaml`: 10 scenarios (input, expected tools, expected facts)
  - [ ] `evals/run_agent.py`: runs scenarios, checks tool sequence + facts, prints a table
- **Done when:** scenario runner works end to end for one provider.
- **Commits:** `feat(agent): persist conversations and traces`, `test(eval): agent scenario runner`

### Day 12 — Chat API with streaming
- **Learn:** FastAPI routers & dependencies; async in Python; Server-Sent Events; signed cookies/JWT basics; rate limiting.
- **Build:**
  - [ ] `POST /auth/demo-login`, `GET /demo/customers`
  - [ ] `POST /chat` streaming SSE events: `token`, `step`, `confirmation`, `done`
  - [ ] `POST /chat/confirm`
  - [ ] Rate limit: per visitor + global daily cap
- **Done when:** `curl -N` shows streamed events and confirmation works.
- **Commits:** `feat(api): demo auth`, `feat(api): streaming chat endpoint`, `feat(api): rate limiting`

### Day 13 — Staff API + API tests
- **Learn:** pagination; httpx `TestClient`; CORS.
- **Build:**
  - [ ] `/staff/approvals` (+ decision), `/staff/tickets`, `/staff/conversations/{id}/trace`, `/staff/analytics`
  - [ ] Role check (staff only)
  - [ ] API tests for auth, ownership and approvals
- **Done when:** full flow works via HTTP: customer requests ₹3,000 refund → staff approves.
- **Commits:** `feat(api): staff endpoints`, `test(api): approval flow`

### Day 14 — Buffer
- [ ] Catch up, refactor, fix flaky bits
- [ ] Add 10 more scenarios + 10 safety scenarios (prompt injection, other customer's order, limit bypass)
- [ ] Update LEARNINGS, tag `v0.2-week2`, optional LinkedIn post
- **Commits:** `test(eval): safety scenarios`, `refactor: ...`

---

## Week 3 — Frontend, evaluation, deploy

Goal by Sunday: a live URL a recruiter can open, and a README with an architecture diagram, demo GIF and eval results.

### Day 15 — Frontend setup + persona picker
- **Learn:** Vite env vars; shadcn/ui; TanStack Query; reading SSE with `fetch` + `ReadableStream`.
- **Build:**
  - [ ] `npm create vite@latest frontend -- --template react-ts`, Tailwind, shadcn/ui, React Router
  - [ ] API client + types (mirror the backend Pydantic models)
  - [ ] Persona picker → demo login → route to chat or staff
- **Commits:** `chore(frontend): scaffold Vite React app`, `feat(frontend): persona picker`

### Day 16 — Customer chat
- **Build:**
  - [ ] Streaming messages via SSE
  - [ ] Live tool-step chips ("Checking your orders…")
  - [ ] Citation popovers, inline order cards
  - [ ] Confirmation card → `/chat/confirm`
  - [ ] Starter prompts, error + "waking up" states
- **Commits:** `feat(frontend): streaming chat`, `feat(frontend): confirmation cards and citations`

### Day 17 — Staff dashboard
- **Build:**
  - [ ] Approvals queue, tickets list/detail
  - [ ] Trace timeline (LLM/tool/retrieval steps with tokens + latency)
  - [ ] Analytics charts (Recharts)
- **Commits:** `feat(frontend): approvals and tickets`, `feat(frontend): trace viewer`, `feat(frontend): analytics`

### Day 18 — Full evaluation + CI
- **Learn:** GitHub Actions basics; secrets in CI.
- **Build:**
  - [ ] Reach 50 retrieval Qs / 30 scenarios / 10 safety cases
  - [ ] `evals/compare_providers.py` → Markdown table (Gemini vs Groq)
  - [ ] GitHub Actions: lint (ruff) + unit tests on every push; small eval subset on manual trigger
- **Commits:** `test(eval): provider comparison`, `ci: lint and test workflow`

### Day 19 — Deploy
- **Learn:** Docker basics (optional), Render and Vercel deploys, CORS and env vars in production.
- **Build:**
  - [ ] Backend on Render (env vars, start command, health check)
  - [ ] Frontend on Vercel (API base URL env var)
  - [ ] Smoke-test every demo persona on the live URL
- **Commits:** `chore(deploy): render config`, `chore(deploy): vercel config`

### Day 20 — README and portfolio polish
- [ ] Architecture diagram (Excalidraw or Mermaid)
- [ ] Demo GIF (customer refund flow + staff approval)
- [ ] Eval results table, data-filter report, key decisions, "what I'd do next"
- [ ] Resume bullets + LinkedIn post
- **Commits:** `docs: README with architecture, demo and results`

### Day 21 — Buffer / stretch
- Pick one: staff insights chat, LangGraph comparison, reranker, LLM-as-judge.
- Tag `v1.0`.

---

## Commit conventions

Use [Conventional Commits](https://www.conventionalcommits.org/): `type(scope): summary`

| Type | Use for |
|---|---|
| `feat` | new behaviour |
| `fix` | bug fix |
| `test` | tests and evals |
| `docs` | documentation |
| `refactor` | code change without behaviour change |
| `chore` | setup, config, dependencies |
| `ci` | GitHub Actions |

Rules: one logical change per commit; commit at least 2–3 times a day; push at the end of each day; tag the end of each week.

## Resources

| Topic | Link |
|---|---|
| uv | https://docs.astral.sh/uv/ |
| FastAPI | https://fastapi.tiangolo.com/tutorial/ |
| SQLAlchemy 2.0 | https://docs.sqlalchemy.org/en/20/tutorial/ |
| Alembic | https://alembic.sqlalchemy.org/en/latest/tutorial.html |
| Pydantic | https://docs.pydantic.dev/latest/ |
| pgvector | https://github.com/pgvector/pgvector |
| Postgres full-text search | https://www.postgresql.org/docs/current/textsearch.html |
| sentence-transformers | https://sbert.net/ |
| Gemini OpenAI compatibility | https://ai.google.dev/gemini-api/docs/openai |
| Groq docs | https://console.groq.com/docs |
| Agent from scratch (video) | https://www.youtube.com/watch?v=t0V9MMQXzrw |
| Human-in-the-loop (video) | https://www.youtube.com/watch?v=FQ37vC63XV4 |
| SSE (MDN) | https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events |
| TanStack Query | https://tanstack.com/query/latest |
| shadcn/ui | https://ui.shadcn.com/ |
