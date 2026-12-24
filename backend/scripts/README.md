# Backend scripts

Scripts that prepare CartCare's data. They are run from the command line and are not part of the API.

## Contents

- [Overview](#overview)
- [Quick start](#quick-start)
- [Real and synthetic data](#real-and-synthetic-data)
- [1. Download the data: `download_data.sh`](#1-download-the-data-download_datash)
- [2. Clean the products: `clean_products.py`](#2-clean-the-products-clean_productspy)
- [3. Clean the reviews: `clean_reviews.py`](#3-clean-the-reviews-clean_reviewspy)
- [Running the scripts again](#running-the-scripts-again)

## Overview

```
Kaggle ── download_data.sh ──► data/raw/amazon.csv ──┐
                                                     ├──► clean_products.py ──► data/processed/products.jsonl
               data/synthetic/batch_*.jsonl ─────────┤
                                                     └──► clean_reviews.py  ──► data/processed/reviews.jsonl
```

| Order | Script | Purpose |
|---|---|---|
| 1 | [`download_data.sh`](download_data.sh) | Download the raw datasets from Kaggle |
| 2 | [`clean_products.py`](clean_products.py) | Build one clean product list |
| 3 | [`clean_reviews.py`](clean_reviews.py) | Build one clean, English-only review list |

The two cleaning scripts do not depend on each other, so they can run in any order.

## Quick start

### Prerequisites

- Backend dependencies: run `uv sync` from `backend/`. This includes the Kaggle CLI.
- A Kaggle API token in `~/.kaggle/`. Create one at [kaggle.com/settings](https://www.kaggle.com/settings) → **API** → **Create New Token**, then `chmod 600` the file.

### Run everything

```bash
# from backend/
./scripts/download_data.sh
uv run python scripts/clean_products.py
uv run python scripts/clean_reviews.py
```

## Real and synthetic data

CartCare combines two sources. They arrive in different shapes, so they are processed differently and then saved in the same format. The `source` field (`real` or `synthetic`) always shows where a row came from.

### How the sources differ

| | Real | Synthetic |
|---|---|---|
| Where it is from | Amazon India dataset on Kaggle | Written by an LLM, see [`data/synthetic/`](../../data/synthetic/README.md) |
| Prices and counts | Text, such as `"₹1,099"` | Already numbers |
| Brand | Not given | Given |
| Duplicate listings | Yes | No |
| Reviews | Up to 8 joined into one text per product | Separate, each with its own title and rating |

### How each one is processed

| Step | Real | Synthetic |
|---|---|---|
| **Products** | Remove duplicates, convert text to numbers, work out the brand | Used as they are |
| **Products, both sources** | Tidy text and categories, read the warranty, add the return window | Same |
| **Reviews: unit checked** | One sentence at a time | One whole review at a time |
| **Reviews: links** | Removed from the text | Not needed, there are none |
| **Reviews: not English** | Only that sentence is removed | The whole review is dropped |
| **Reviews: result** | One row per product, no title or rating | One row per review, with title and rating |

### Why real reviews are not split

The reviews in a real product's text are separated by commas, but the reviews contain commas too:

```
Charging is really fast, good product.,Till now satisfied with the quality.
```

These are two reviews, but splitting on commas would give three. The text is therefore kept as one block. Dropping a whole block because of one Hindi sentence would also lose the good reviews next to it, so only that sentence is removed.

## 1. Download the data: `download_data.sh`

Downloads only the files CartCare uses. It stops with an error if a download does not produce the expected file.

### Output

Saved in `data/raw/`:

| File | Source | Used for |
|---|---|---|
| `amazon.csv` | [karkavelrajaj/amazon-sales-dataset](https://www.kaggle.com/datasets/karkavelrajaj/amazon-sales-dataset) | Products and their reviews (Amazon India) |
| `Amazon Sale Report.csv` | [thedevastator/unlock-profits-with-e-commerce-sales-data](https://www.kaggle.com/datasets/thedevastator/unlock-profits-with-e-commerce-sales-data) | Order patterns for the data generator |

## 2. Clean the products: `clean_products.py`

Puts the real and synthetic products in the same shape and saves them in one file.

### What it does

| Step | Example | Applies to |
|---|---|---|
| Drops listings that were scraped twice | 1,465 rows → 1,351 products | Real |
| Turns text into numbers | `"₹1,099"` → `1099.0`, `"24,269"` → `24269` | Real |
| Empties broken values | rating `"\|"` → `null` | Real |
| Works out the brand from the title | `"Wayona Nylon Braided USB…"` → `Wayona` | Real |
| Leaves out reviewer names and IDs | `user_name`, `user_id` | Real |
| Makes categories readable | `Home&Kitchen` → `Home & Kitchen` | Both |
| Reads the warranty from the features | `"1 year manufacturer warranty"` → `12` | Both |
| Adds the store's return window | Electronics → `7` days | Both |

### Checks before saving

Every product must have a unique ID, a title, and a price that is above 0 and not above the MRP. If any check fails, the script lists the problems and stops without writing the file.

### Output

`data/processed/products.jsonl`, one product per line:

| Field | Meaning |
|---|---|
| `id` | Amazon product ID, or `SYN-NNNN` for synthetic products |
| `title`, `brand` | `brand` is `null` when the title does not contain one |
| `category`, `subcategory` | First and last level of the original category path |
| `price`, `mrp` | Selling price and list price, in rupees |
| `rating`, `rating_count` | Average rating and number of ratings |
| `features` | List of feature bullets |
| `return_window_days` | Store policy: 7 days for Electronics and Computers & Accessories, 10 for everything else |
| `warranty_months` | `null` when the listing does not clearly state a product warranty |
| `source` | `real` or `synthetic` |

### Limitations

- **Brands are a best guess.** The script takes the first word of a real title and corrects the known exceptions listed in `BRAND_FIXES`.
- **Many warranties are empty.** If a listing states no warranty, or only covers a part ("5 years on motor"), the value stays `null`. This way the agent does not promise a warranty that does not exist.

## 3. Clean the reviews: `clean_reviews.py`

Removes links and text that is not English, then saves the reviews of both sources in one file.

### What it does

**Real reviews**, for each product:

1. Take the product's joined review text.
2. Remove links.
3. Split the text into sentences.
4. Remove sentences that are not English, and pieces that are only punctuation, such as `-`.
5. Join the remaining sentences and save them as one row.

**Synthetic reviews**, for each review:

1. Drop it if it has fewer than 3 words.
2. Drop it if it is not English.
3. Otherwise save it as its own row.

### How text is recognised as not English

Both sources use the same check, `is_english()`:

| Kind | Rule | Example |
|---|---|---|
| Indian scripts | Contains a letter from one of those alphabets | `बहुत अच्छा` |
| Hinglish (Hindi in English letters) | At least 20% of the words are in a list of common Hindi words | `Sound achi hai` |

Emojis are kept, because they say something about the customer's opinion.

### Output

`data/processed/reviews.jsonl`, one row per line:

| Field | Real | Synthetic |
|---|---|---|
| `id` | `<product_id>-R` | `SYN-NNNN-Rn` |
| `product_id` | The product in `products.jsonl` | Same |
| `rating` | `null`, the data has no rating per review | 1–5 |
| `title` | `null` | Review title |
| `text` | All of the product's reviews | One review |
| `source` | `real` | `synthetic` |

### Limitations

- **Some Hinglish stays in.** The filter uses a word list, so it misses some mixed sentences. The list leaves out words that are also English, such as "me" and "main", because removing good English reviews would be worse.
- **Some products share the same reviews.** Amazon shows one set of reviews for all versions of a product, such as two sizes of the same TV.

## Running the scripts again

All three scripts are safe to run as often as you like.

| Script | On a second run |
|---|---|
| `download_data.sh` | Skips files that already exist. To download one again, delete it from `data/raw/` first. |
| `clean_products.py` | Replaces `products.jsonl`. Nothing is added twice. |
| `clean_reviews.py` | Replaces `reviews.jsonl`. Nothing is added twice. |

The cleaning scripts only read from `data/raw/` and `data/synthetic/`, and never change those files. The same input always gives the same output. Do not edit files in `data/processed/` by hand, because the next run overwrites them. Change the script or its input instead.

`data/raw/` and `data/processed/` are git-ignored, because anyone can recreate them with these scripts.
