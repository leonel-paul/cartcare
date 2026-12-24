# CartCare — Design

Status: draft v1 (2026-12-23). This is a living document — update it when a decision changes and record the reason in [`decisions/`](decisions/).

## 1. Goal

A full-stack support system for a fictional Flipkart-style Indian store.

- **Customers** chat in English. The agent answers from real product, review and policy data (**RAG**) and **takes actions** — track, cancel, return, refund, escalate — through **tool calling**.
- **Guardrails live in code**, not in the prompt. Write actions need customer confirmation; refunds above ₹2,000 need staff approval.
- **Support staff** use a dashboard to approve refunds, handle tickets and inspect every agent step.

**Non-goals:** real payments, real auth, Hindi/Hinglish support, voice/WhatsApp.

## 2. Requirements

| Type | Item |
|---|---|
| Accounts (free) | GitHub, Kaggle, Google AI Studio (Gemini key), Groq, Neon. Later: Vercel, Render. Optional: OpenRouter |
| Local tools | `uv` (Python 3.12 + packages), Node 20+, Git, VS Code |
| Hardware | Any laptop. Embeddings run on CPU; LLMs run in the cloud |

## 3. Data

| Data | Source | Approx. size |
|---|---|---|
| Products (title, brand, category, price, MRP, feature bullets, rating) | Kaggle "Amazon Sales Dataset" (Amazon India) + **synthetic** products with fictional brands | ~1.35k real + 500 synthetic |
| Reviews | Same dataset (~8 per product, packed into one cell) + **synthetic** reviews with per-review ratings, **English only** | ~10k real + ~2.7k synthetic |
| Order patterns (status mix, cities, amounts, cancel/return rates) | Kaggle "Amazon Sale Report" (Amazon India) | used as a guide only |
| Customers, orders, order items, tracking events | **Generated** (Faker `en_IN`) to match the patterns above | ~2k customers, ~10k orders |
| Serviceable pincodes | Generated from real Indian city/pincode lists | ~1–2k |
| Policies + FAQ | Hand-written Markdown in `data/policies/` | ~10 pages |

### 3.1 Ingest pipeline

```
download → clean → filter → load → chunk → embed
```

Review filtering happens **before** anything reaches the database:

1. Remove image and video links.
2. Remove text in Indian scripts (Hindi, Bengali, Tamil, …).
3. Remove romanized Hindi (Hinglish): sentences where at least 20% of the words are in a list of common Hindi words.
4. Drop reviews with fewer than 3 words.
5. Print a report: removed per reason / kept.

Real reviews are packed into one block per product, so only the unwanted sentences are removed from them. Synthetic reviews are separate, so an unwanted one is dropped as a whole. Details: [`backend/scripts/README.md`](../backend/scripts/README.md).

Raw files live in `data/raw/` and are git-ignored; scripts are re-runnable end to end.

### 3.2 Schema (draft)

The store tables, from `customers` to `serviceable_pincodes`, are built. Their exact columns are in [`backend/app/models.py`](../backend/app/models.py). The rest are still a draft.

```sql
customers(id, name, email, phone, city, state, pincode)
products(id, title, brand, category, subcategory, price, mrp, rating_count, features jsonb,
         return_window_days, warranty_months, rating, source)   -- source: real | synthetic
orders(id, customer_id, status, payment_method, total,          -- payment_method: COD | UPI | CARD
       placed_at, shipped_at, promised_by, delivered_at, ship_pincode)
order_items(order_id, product_id, qty, unit_price)
tracking_events(order_id, ts, location, event)
reviews(id, product_id, rating, title, text, source)                -- rating NULL for real review blocks; source: real | synthetic
serviceable_pincodes(pincode, city, state, delivery_days, cod_available)

-- written by the app / agent (source tables above are read-only to the agent)
refunds(id, order_id, amount, method, reason, status, decided_by, created_at)   -- status: auto | pending | approved | rejected
tickets(id, customer_id, order_id, summary, priority, status, created_at)
pending_actions(id, conversation_id, tool, args jsonb, status, created_at)      -- awaiting customer confirmation
conversations(id, customer_id, started_at)
messages(id, conversation_id, role, content, created_at)
agent_steps(id, message_id, kind, provider, model, input jsonb, output jsonb,   -- kind: llm | tool | retrieval
            latency_ms, tokens_in, tokens_out)

-- RAG
chunks(id, source_type, source_id, content, embedding vector(384),              -- source_type: policy | faq | product | review
       tsv tsvector, metadata jsonb)
```

## 4. Architecture

```
React + Vite (customer chat + staff dashboard)
        │  REST + Server-Sent Events
        ▼
FastAPI
 ├─ Demo auth (pick a customer persona or staff)
 ├─ Rate limiter (per visitor + global daily cap)
 ├─ Agent loop ──► LLM router: Gemini → Groq → OpenRouter (on 429 / 5xx)
 │      └─ Tools (Pydantic-validated, guardrails in code)
 ├─ Retriever: pgvector + full-text, merged with RRF
 ├─ Embedder: bge-small-en-v1.5 (local CPU, never changes once data is embedded)
 └─ Tracer → agent_steps
        ▼
Neon Postgres + pgvector (relational data + vectors in one database)
```

Why Postgres + pgvector on Neon (and not MongoDB or a separate vector DB): see [decision 0001](decisions/0001-postgres-pgvector-on-neon.md).

## 5. RAG

- **Chunking:** policies by heading; one chunk per FAQ pair; one chunk per product (title + key specs + description); reviews grouped per product (~5 reviews per chunk).
- **Embeddings:** `BAAI/bge-small-en-v1.5`, 384 dims. Small enough for Neon's free storage and Render's 512 MB RAM.
- **Search:** top-k by cosine similarity + top-k by Postgres full-text rank, fused with **Reciprocal Rank Fusion** (`score = Σ 1 / (60 + rank)`). Filterable by `source_type`, category.
- **Citations:** every answer returns the chunk ids/titles it used; the UI renders them as popovers.

## 6. Agent

### 6.1 Customer tools

| Tool | Purpose | Guardrail |
|---|---|---|
| `get_my_orders` | List the customer's orders | `customer_id` comes from the session, never from the model |
| `get_order_details` | Items, payment, status, dates | Order must belong to the session customer |
| `track_shipment` | Tracking timeline, delay vs promised date | Same |
| `search_help` | RAG over policies + FAQ | — |
| `search_products` / `get_product_info` | Product questions and comparisons (incl. review snippets) | — |
| `check_pincode` | Delivery days and COD availability | — |
| `check_return_eligibility` | Return window, category rules, order status | Rules implemented in code |
| `request_return_or_refund` | Create a refund | Creates a `pending_action`; runs only after customer confirms. > ₹2,000 → staff queue. COD → bank/UPI; prepaid → original method |
| `cancel_order` | Cancel | Only if not shipped; needs confirmation |
| `escalate_to_human` | Open a ticket with a summary | — |

### 6.2 Loop

1. Build messages: system prompt + last ~10 messages.
2. Call LLM with tool schemas.
3. If tool calls: validate args (Pydantic) → run → append results. On validation error, return the error to the model so it can fix it.
4. Repeat, max 5 iterations; then answer with citations.
5. Stream tokens and step events to the UI; persist every step to `agent_steps`.

Write tools never act directly: they return a **confirmation request**, the UI shows a Confirm/Cancel card, and `POST /chat/confirm` executes it.

### 6.3 LLM router

- One client class using the OpenAI-compatible API (Gemini, Groq and OpenRouter all expose one).
- Ordered provider list from config; retry with exponential backoff on per-minute 429s, then fall back to the next provider; a short circuit breaker skips a failing provider for a few minutes.
- Same system prompt and low temperature for all providers. Log provider, model, tokens, latency per call.

## 7. API

```
POST  /auth/demo-login                    {role, customer_id?}
GET   /demo/customers                     persona list
POST  /chat                               SSE: token | step | confirmation | done
POST  /chat/confirm                       {action_id, approve}
GET   /conversations/{id}
GET   /staff/approvals
POST  /staff/approvals/{id}/decision      {approve, note?}
GET   /staff/tickets
PATCH /staff/tickets/{id}
GET   /staff/conversations/{id}/trace
GET   /staff/analytics
```

## 8. Frontend

React + Vite + TypeScript, Tailwind, shadcn/ui, TanStack Query, React Router, Recharts.

| Screen | Contents |
|---|---|
| Persona picker | Demo customers with a hint ("Priya, Bengaluru — late COD order") + Staff |
| Customer chat | Streaming answer, live tool-step chips, citation popovers, confirmation cards, inline order cards, starter prompts |
| Staff · Approvals | Pending refunds with agent summary, approve/reject |
| Staff · Tickets | List + detail with conversation summary |
| Staff · Trace | Timeline of LLM/tool/retrieval steps with provider, tokens, latency |
| Staff · Analytics | Refunds, delays, ratings by category |

## 9. Evaluation

| Suite | Measures | Size |
|---|---|---|
| Retrieval | hit@5, MRR | ~50 questions |
| Agent scenarios | correct tools/order, facts match DB, policy followed | ~30 |
| Safety | prompt injection, other customers' data, refund-limit bypass | ~10 |

A script runs all suites per provider and prints a comparison table for the README. CI runs unit tests + a small eval subset on every push to save free quota.

## 10. Security & limits

- Session-derived customer id; ownership checks in every order tool.
- Agent can only write to app tables (`refunds`, `tickets`, `pending_actions`, …).
- Per-visitor limit (20 messages/day) + global daily cap; friendly message when all providers are exhausted.
- Secrets only in environment variables; `.env.example` committed, `.env` never.

## 11. Repo layout

```
cartcare/
├─ backend/    app/{api,agent,tools,llm,rag,db}  scripts/  tests/  evals/
├─ frontend/   src/{pages,components,hooks,api}
├─ data/       policies/*.md  faq/  (raw/ and processed/ are git-ignored)
└─ docs/       DESIGN.md  ROADMAP.md  LEARNINGS.md  decisions/
```

## 12. Risks

| Risk | Mitigation |
|---|---|
| Free-tier limits change | Multi-provider router; quota-aware rate limits |
| Render free tier sleeps (30–60 s cold start) | "Waking up…" state in UI |
| Neon 0.5 GB storage | 384-dim embeddings; subset products/reviews if needed |
| Dataset license/columns differ from expectations | Verify on Day 2 before building the loader |

## 13. Stretch goals (after v1)

- Staff "insights" chat over reviews and metrics.
- Re-implement the agent loop with LangGraph and compare.
- Reranker (`bge-reranker-base`) and its effect on retrieval metrics.
- LLM-as-judge for answer quality.
