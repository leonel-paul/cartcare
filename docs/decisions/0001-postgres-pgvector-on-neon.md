# 0001 — Postgres + pgvector on Neon as the single database

Date: 2026-12-23
Status: accepted

## Context

CartCare stores two kinds of data and the agent needs both, often in the same question:

| Kind | Examples | How it's queried |
|---|---|---|
| Relational | customers, orders, order items, products, refunds, tickets, chat history | Exact filters and joins: "orders where customer_id = 42 and status = 'shipped'" |
| Vectors (embeddings) | policies, FAQ, product descriptions, reviews turned into 384-number lists | Similarity: "chunks closest in meaning to *can I return earphones?*" |

The core data is strongly linked:

```
customer ──< orders ──< order_items >── products ──< reviews
                │
                ├──< tracking_events
                └──< refunds / tickets
```

Actions like refunds must follow rules that should never be broken (an order belongs to a real customer; a refund and its status change happen together or not at all).

Constraints: free tier only, laptop with ~7.7 GB RAM available to WSL, a live demo that must keep working for weeks while recruiters look at it.

## What "vectors in Postgres" means

pgvector adds a column type `vector(n)` to Postgres, just like `text` or `integer`. A vector is ordinary data in an ordinary row, queried with SQL plus a distance operator (`<=>` = cosine distance):

```sql
SELECT content
FROM chunks
WHERE source_type = 'product' AND category = 'audio'  -- normal SQL filter
ORDER BY embedding <=> :question_vector                -- similarity search
LIMIT 5;
```

One query filters, joins and ranks by meaning.

## Options considered

### SQL vs NoSQL

| | SQL (Postgres) | Document NoSQL (MongoDB) |
|---|---|---|
| Data shape | Tables with fixed columns, linked by ids | JSON-like documents, flexible shape |
| Relationships | Joins | Nesting/duplication, or `$lookup` / joins in app code |
| Integrity | Types, NOT NULL, foreign keys, constraints enforced by the DB | Mostly enforced by the app |
| Transactions | Core strength | Supported, less central |
| Flexible fields (product specs) | `jsonb` column | Native |
| Vector search | pgvector | Atlas Vector Search |
| Keyword search | Built-in full-text search | Atlas Search |
| Learning value | SQL — asked in almost every backend/data role | MongoDB query language |

MongoDB would be the better fit for a catalog-only app with highly varied fields and few relationships. Our data is mostly relational, so SQL fits; the flexible part (specs) is covered by `jsonb`.

### Where to run Postgres + pgvector

| Option | Pros | Cons |
|---|---|---|
| **Neon** (chosen) | No install, no local RAM; pgvector included; branching (dev vs demo copies); free projects aren't deleted for inactivity; reachable from the deployed backend | ~0.5 GB free storage; needs internet; ~1 s wake-up after idle |
| Supabase | pgvector, good dashboard, ~500 MB free | Free projects pause after ~1 week idle — demo could be down when a recruiter visits; extras (auth, storage) unused |
| Local Postgres in WSL | Unlimited, offline, fastest | pgvector setup; uses scarce RAM; still need a hosted DB for the demo |
| Postgres in Docker | Reproducible | Docker not installed; Docker Desktop is RAM-heavy |
| Render Postgres | Same platform as the backend | Free databases expire after ~30 days |
| Railway / Aiven / others | Some free offers | Trial credits or tighter limits; no clear advantage |

### Separate vector database

| Option | Pros | Cons |
|---|---|---|
| Pinecone / Qdrant Cloud / Weaviate | Built for vector search at very large scale | Still need Postgres for orders → two systems, syncing, filter+search becomes two calls merged in Python; overkill for ~50k chunks |
| Chroma (local) | Very easy start | Same two-system problem; awkward to host |
| SQLite + sqlite-vec | Single file, zero setup | Weaker full-text search and concurrency; less resume value; awkward to host |

## Decision

Use **Postgres + pgvector, hosted on Neon** (region: Singapore, closest to India) as the only database — relational tables, `jsonb` specs, full-text search and vectors all in one place.

## Consequences

Easier:
- One connection, one backup, one schema; hybrid search (vector + keyword + filters) in plain SQL.
- Database-enforced integrity and transactions for refunds and order changes.
- Same database for development and the live demo; a `dev` branch for experiments.

Harder / to watch:
- 0.5 GB cap → use 384-dim embeddings; subset products/reviews if needed.
- Needs internet for development.
- Cold start after idle (~1 s) adds to the first request.
- At tens of millions of vectors a dedicated vector DB (Qdrant, Pinecone) would be worth reconsidering.

Interview summary: *"My data is relational and refunds need transactions, so I used Postgres. Flexible product specs live in `jsonb` and embeddings in a pgvector column, so a single SQL query can filter, join and search by meaning. A separate vector database would add a second system without benefit at ~50k chunks."*
