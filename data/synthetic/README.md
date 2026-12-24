# Synthetic products and reviews

Products and reviews written by an LLM (Claude) to add variety to the real Amazon India dataset. Why and how: [decision 0002](../../docs/decisions/0002-datasets.md).

- **Fictional brands only** (Tezbolt, Kavira, Zyntro, …). No invented specs for real brands' products.
- Categories use the exact category paths from the real dataset (`amazon.csv`), and prices follow the real price ranges per category.
- Every product and review is tagged `"source": "synthetic"`.
- License: CC BY-NC-SA 4.0, following the source dataset.

## Format

JSON Lines: one product per line, with its reviews nested.

```json
{
  "product_id": "SYN-0001",
  "source": "synthetic",
  "product_name": "Tezbolt USB-C to USB-C 60W Fast Charging Cable, ...",
  "brand": "Tezbolt",
  "category": "Computers&Accessories|Accessories&Peripherals|Cables&Accessories|Cables|USBCables",
  "price": 299,
  "mrp": 899,
  "about_product": ["Supports up to 60W Power Delivery ...", "..."],
  "rating": 4.1,
  "rating_count": 8412,
  "reviews": [
    {"review_id": "SYN-0001-R1", "rating": 5, "title": "Charges my laptop fine", "content": "..."}
  ]
}
```

| Field | Notes |
|---|---|
| `product_id` | `SYN-NNNN`, never overlaps real Amazon IDs |
| `price`, `mrp` | Rupees, numbers (not text like the raw CSV) |
| `about_product` | List of feature bullets |
| `rating`, `rating_count` | Product-level average and count, as shown on a store page |
| `reviews[].rating` | 1–5 per review (the real data has no per-review rating) |

## Batches

| File | Products | Reviews |
|---|---|---|
| `batch_001.jsonl` | SYN-0001 – SYN-0025 | 144 |
| `batch_002.jsonl` | SYN-0026 – SYN-0050 | 134 |
| `batch_003.jsonl` | SYN-0051 – SYN-0075 | 135 |
| `batch_004.jsonl` | SYN-0076 – SYN-0100 | 142 |
| `batch_005.jsonl` | SYN-0101 – SYN-0125 | 139 |
| `batch_006.jsonl` | SYN-0126 – SYN-0150 | 139 |
| `batch_007.jsonl` | SYN-0151 – SYN-0175 | 132 |
| `batch_008.jsonl` | SYN-0176 – SYN-0200 | 137 |
| `batch_009.jsonl` | SYN-0201 – SYN-0225 | 138 |
| `batch_010.jsonl` | SYN-0226 – SYN-0250 | 136 |
| `batch_011.jsonl` | SYN-0251 – SYN-0275 | 138 |
| `batch_012.jsonl` | SYN-0276 – SYN-0300 | 136 |
| `batch_013.jsonl` | SYN-0301 – SYN-0325 | 146 |
| `batch_014.jsonl` | SYN-0326 – SYN-0350 | 132 |
| `batch_015.jsonl` | SYN-0351 – SYN-0375 | 136 |
| `batch_016.jsonl` | SYN-0376 – SYN-0400 | 128 |
| `batch_017.jsonl` | SYN-0401 – SYN-0425 | 140 |
| `batch_018.jsonl` | SYN-0426 – SYN-0450 | 139 |
| `batch_019.jsonl` | SYN-0451 – SYN-0475 | 134 |
| `batch_020.jsonl` | SYN-0476 – SYN-0500 | 142 |
| **Total** | **500** | **2,747** |
