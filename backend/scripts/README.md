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
| `amazon.csv` | [karkavelrajaj/amazon-sales-dataset](https://www.kaggle.com/datasets/karkavelrajaj/amazon-sales-dataset) | Products and their reviews (Amazon India) |
| `Amazon Sale Report.csv` | [thedevastator/unlock-profits-with-e-commerce-sales-data](https://www.kaggle.com/datasets/thedevastator/unlock-profits-with-e-commerce-sales-data) | Order patterns for the data generator |

`data/raw/` is git-ignored; raw data is never committed.
