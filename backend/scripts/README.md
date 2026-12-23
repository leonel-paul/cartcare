# Backend scripts

One-off and pipeline scripts run from the command line. They are not part of the API.

| Script | Purpose |
|---|---|
| [`download_data.sh`](download_data.sh) | Download the raw datasets from Kaggle into `data/raw/` |

## `download_data.sh`

Downloads only the files CartCare uses, skips files that already exist, and fails loudly if a download doesn't produce the expected file.

### Prerequisites

- Backend dependencies installed: `uv sync` (from `backend/`) — this includes the Kaggle CLI.
- A Kaggle API token in `~/.kaggle/` — create one at [kaggle.com/settings](https://www.kaggle.com/settings) → **API** → **Create New Token**, then `chmod 600` the file.

### Usage

```bash
# from the repository root
./backend/scripts/download_data.sh
```

To force a fresh download, delete the file from `data/raw/` and run the script again.

### Output

| File | Source | Used for |
|---|---|---|
| `flipkart_com-ecommerce_sample.csv` | [PromptCloudHQ/flipkart-products](https://www.kaggle.com/datasets/PromptCloudHQ/flipkart-products) | Product catalog |
| `Dataset-SA.csv` | [niraliivaghani/flipkart-product-customer-reviews-dataset](https://www.kaggle.com/datasets/niraliivaghani/flipkart-product-customer-reviews-dataset) | Product reviews |
| `flipkart_product.csv` | [mansithummar67/flipkart-product-review-dataset](https://www.kaggle.com/datasets/mansithummar67/flipkart-product-review-dataset) | Product reviews (alternative) |
| `Amazon Sale Report.csv` | [thedevastator/unlock-profits-with-e-commerce-sales-data](https://www.kaggle.com/datasets/thedevastator/unlock-profits-with-e-commerce-sales-data) | Order patterns for the data generator |

`data/raw/` is git-ignored; raw data is never committed.
