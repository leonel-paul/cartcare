#!/usr/bin/env bash
# Download the raw datasets used by CartCare into data/raw/.
# Requires a Kaggle API token in ~/.kaggle/ (see https://www.kaggle.com/settings).
set -euo pipefail

BACKEND_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RAW_DIR="$(cd "$BACKEND_DIR/.." && pwd)/data/raw"

# Each entry: "<kaggle dataset ref>|<file within the dataset>"
DATASETS=(
  "PromptCloudHQ/flipkart-products|flipkart_com-ecommerce_sample.csv"
  "niraliivaghani/flipkart-product-customer-reviews-dataset|Dataset-SA.csv"
  "mansithummar67/flipkart-product-review-dataset|flipkart_product.csv"
  "thedevastator/unlock-profits-with-e-commerce-sales-data|Amazon Sale Report.csv"
)

kaggle() {
  uv run --project "$BACKEND_DIR" --quiet kaggle "$@"
}

mkdir -p "$RAW_DIR"

for entry in "${DATASETS[@]}"; do
  ref="${entry%%|*}"
  file="${entry#*|}"
  target="$RAW_DIR/$file"

  if [[ -f "$target" ]]; then
    echo "✓ $file (already downloaded)"
    continue
  fi

  echo "↓ $file  ←  $ref"
  kaggle datasets download "$ref" --file "$file" --path "$RAW_DIR" --unzip --quiet

  # Small files arrive unzipped; extract any zip the CLI left behind.
  zip_file="$RAW_DIR/$file.zip"
  if [[ -f "$zip_file" ]]; then
    uv run --project "$BACKEND_DIR" --quiet python -m zipfile -e "$zip_file" "$RAW_DIR"
    rm "$zip_file"
  fi

  if [[ ! -f "$target" ]]; then
    echo "✗ expected $target after download" >&2
    exit 1
  fi
done

echo
echo "Raw data in $RAW_DIR:"
ls -lh "$RAW_DIR"
