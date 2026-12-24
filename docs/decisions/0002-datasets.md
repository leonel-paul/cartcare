# 0002 — Datasets: Amazon India products and reviews, plus labelled synthetic data

Date: 2026-12-24
Status: accepted

## Context

The agent answers product questions from two things that must be linked: the product (name, price, features) and what customers said about it. In the database that link is `reviews.product_id`.

The first plan used three Flipkart datasets from Kaggle. Exploring them (`backend/notebooks/01_explore.ipynb`) showed they could not work together:

| File | Rows | Problem |
|---|---|---|
| `flipkart_com-ecommerce_sample.csv` (catalog) | 20,000 (12,676 distinct names) | Mostly fashion, from an older scrape |
| `Dataset-SA.csv` (reviews) | 205,052 (958 distinct products) | Mostly electronics and appliances, from a newer scrape |
| `flipkart_product.csv` (reviews, backup) | 189,874 | Not valid UTF-8; loading as latin-1 garbles `₹` and emojis |

**0 of the 958 reviewed products appear in the catalog**, even after lowercasing and collapsing whitespace. There is no shared ID, so reviews could not be attached to catalog products.

## Options considered

- **Merge the two Flipkart product lists** — honest, but the 958 reviewed products would have only a name and price.
- **Attach reviews to catalog products by category** — fake links (an air-cooler review on a shirt); rejected.
- **Amazon Reviews 2023 (McAuley Lab)** — large, linked and rich, but US data in dollars, and English-only so no language filtering to learn from.
- **Several single-category Flipkart datasets** — different formats and licenses per file, often without product details.
- **Amazon India "Amazon Sales Dataset"** — small, but Indian, in rupees, and every product comes with its reviews.
- **Generate everything with an LLM** — full control, but nothing real to show.

## Decision

Use **Amazon India "Amazon Sales Dataset"** ([Kaggle](https://www.kaggle.com/datasets/karkavelrajaj/amazon-sales-dataset), CC BY-NC-SA 4.0) as the real source of products and reviews, and **add labelled synthetic products and reviews** written by an LLM. Keep the **Amazon Sale Report** for order patterns only (status, payment and city mix for the order generator). Drop all Flipkart files.

### What the real dataset contains

`amazon.csv`: 1,465 rows, 16 columns, one row per product listing.

| Category | Distinct products | Biggest subcategories |
|---|---|---|
| Electronics | 490 | TV & video accessories, mobile accessories, headphones, wearables |
| Home & Kitchen | 448 | Kitchen appliances, heating/cooling/air quality |
| Computers & Accessories | 375 | Cables and peripherals, networking |
| Other (office, toys, car, …) | 38 | — |

Prices ₹39–₹77,990 (median ₹899), MRP always present. About 10.6k reviews in total.

### Known problems (handled in Day 3 cleaning)

1. **Duplicate products** — 1,465 rows but 1,351 distinct `product_id`s (the same listing scraped twice).
2. **Reviews packed into one cell** — up to 8 reviews per product, joined by commas in `review_content`. Review text also contains commas, so splitting on commas gives the right count in only 13% of rows. Reviews are kept as **one block per product**.
3. **No per-review rating** — only the product's average `rating`.
4. **Scraping leftovers** — image URLs inside 215 products' review text.
5. **Some Hindi** — Devanagari in 45 products' reviews.
6. **Text numbers** — prices like `"₹1,099"`, counts like `"24,269"`; one product has `rating = "|"`.
7. **Reviewer names and IDs** — `user_name` and `user_id` belong to real people. CartCare does not need them, so cleaning leaves them out.

### Synthetic data

- **500 products** (~27% of the store), written in batches of 25 by Claude and stored in `data/synthetic/` as JSON Lines (committed, so it is reviewable). Capped there so the store stays mostly real.
- Spread across the real subcategories in proportion to the real data, with similar price ranges.
- Synthetic reviews go only on synthetic products, never on real brands' products.
- **Fictional brand names only** — no invented specs for real brands' products.
- Reviews are individual, each with its own 1–5 rating and a realistic spread.
- Every row carries `source = "synthetic"`; real rows get `source = "real"`.

## Consequences

- Reviews are now always linked to their product.
- The catalog is small (~1.35k real products) but enough for a support demo; synthetic data adds variety.
- Real and synthetic reviews have different shapes (one block per product without a rating vs. one row per review with a rating), so the `reviews` schema needs a nullable `rating` and a `source` column. This fits RAG anyway: DESIGN §5 already chunks reviews in groups per product.
- The Hindi/Hinglish filter is still needed, but it has less to do.
- License: CC BY-NC-SA 4.0 means non-commercial use with attribution, and cleaned or synthetic product data must be shared under the same license.
- Recruiters can see what is real and what is generated (README "Data sources").
