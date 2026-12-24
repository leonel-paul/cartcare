"""Build one clean product list from the real and synthetic data.

Reads   data/raw/amazon.csv and data/synthetic/batch_*.jsonl
Writes  data/processed/products.jsonl (one product per line)

Run from backend/:  uv run python scripts/clean_products.py
"""

import json
import re
from collections import Counter
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
RAW_FILE = DATA_DIR / "raw" / "amazon.csv"
SYNTHETIC_DIR = DATA_DIR / "synthetic"
OUTPUT_FILE = DATA_DIR / "processed" / "products.jsonl"

# Store policy: days a customer has to return an item, by top-level category.
RETURN_WINDOW_DAYS = {
    "Electronics": 7,
    "Computers & Accessories": 7,
    "Home & Kitchen": 10,
}
DEFAULT_RETURN_WINDOW_DAYS = 10

# Titles where the first word alone is not the right brand: "start of title" -> brand.
BRAND_FIXES = {
    "amazon brand - solimo": "Solimo",
    "amazon": "Amazon Basics",
    "ant esports": "Ant Esports",
    "ao smith": "AO Smith",
    "black + decker": "Black+Decker",
    "cp plus": "CP Plus",
    "dr trust": "Dr Trust",
    "eureka forbes": "Eureka Forbes",
    "green tales": "Green Tales",
    "!!haneul": "Haneul",
    "heart home": "Heart Home",
    "hul pureit": "Pureit",
    "infinity (jbl": "Infinity",
    "instant pot": "Instant Pot",
    "kitchen kit": "Kitchen Kit",
    "kitchen mart": "Kitchen Mart",
    "kuber industries": "Kuber Industries",
    "ls lapster": "Lapster",
    "maharaja whiteline": "Maharaja Whiteline",
    "morphy richards": "Morphy Richards",
    "newly launched boult": "Boult",
    "noise_colorfit": "Noise",
    "orient electric": "Orient Electric",
    "pick ur needs": "Pick Ur Needs",
    "table magic": "Table Magic",
    "ttk prestige": "Prestige",
    "usb charger, oraimo": "Oraimo",
    "western digital": "Western Digital",
    "white feather": "White Feather",
}
# First words that describe the product. These titles have no brand, so it is left empty.
NOT_BRANDS = {
    "!!1000",
    "10k",
    "4",
    "brand",
    "empty",
    "generic",
    "milk",
    "model-p4",
    "monitor",
    "multifunctional",
    "personal",
    "portable",
    "remote",
    "room",
    "silicone",
    "universal",
}

# A warranty length is a number and a unit close to the word "warranty", in either order:
# "1 year manufacturer warranty", "6-Months Limited Warranty", "Warranty: 2 years on product".
DURATION = r"(?P<number>\d+|one|two|three|five)[\s-]*(?P<unit>year|yr|month|day)s?\b"
WARRANTY_PATTERNS = [
    re.compile(r"(?<!\+)\b" + DURATION + r"[^|.;,\d]{0,40}\bwarranty", re.IGNORECASE),
    re.compile(r"\bwarranty\b[^|.;,\d]{0,25}?\b" + DURATION, re.IGNORECASE),
]
# "5 years on motor" covers one part, not the whole product, so it must not be used.
PART = (
    r"(?:(?:inner|heating) \w+|tank|motor|element|panel|compressor|accessories|battery|charger)\b"
)
PART_AFTER = re.compile(r"^\s*(?:warranty\s*)?(?:on|for)\s+(?:the\s+)?" + PART, re.IGNORECASE)
PART_BEFORE = re.compile(r"\b" + PART + r"\s*:?\s*$", re.IGNORECASE)
NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "five": 5}


def parse_number(text: str) -> float | None:
    """Turn '₹1,099' or '24,269' into a number. Missing or broken values ('|') become None."""
    digits = re.sub(r"[₹,\s]", "", str(text))
    try:
        number = float(digits)
    except ValueError:
        return None
    # pandas reads an empty cell as NaN, the only value that is not equal to itself.
    return number if number == number else None


def clean_text(text: str) -> str:
    """Collapse repeated spaces and line breaks, and trim the ends."""
    return " ".join(str(text).split())


def readable_category(name: str) -> str:
    """Turn 'Home&Kitchen' into 'Home & Kitchen' and 'HDMICables' into 'HDMI Cables'."""
    name = name.replace("&", " & ").replace(",", ", ")
    name = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name)  # SmartWatches -> Smart Watches
    name = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", name)  # HDMICables -> HDMI Cables
    return clean_text(name)


def guess_brand(title: str) -> str | None:
    """The real data has no brand column, but titles almost always start with the brand."""
    lower_title = title.lower()
    for start, brand in BRAND_FIXES.items():
        if lower_title.startswith(start):
            return brand
    first_word = title.split()[0].strip(",.®™")
    return None if first_word.lower() in NOT_BRANDS else first_word


def find_warranty_months(features: list[str]) -> int | None:
    """Read the product warranty from the feature bullets.

    None means the listing does not clearly state one. A wrong warranty is worse than a
    missing one, because the support agent would promise it to a customer.
    """
    for feature in features:
        matches = [match for pattern in WARRANTY_PATTERNS for match in pattern.finditer(feature)]
        for match in sorted(matches, key=lambda match: match.start()):
            before, after = feature[: match.start()], feature[match.end() :]
            covers_part_only = (
                PART_BEFORE.search(before)
                or PART_BEFORE.search(match.group())
                or PART_AFTER.search(after)
            )
            if covers_part_only:
                continue
            number = match["number"].lower()
            amount = NUMBER_WORDS.get(number) or int(number)
            unit = match["unit"].lower()
            if unit == "day":
                return round(amount / 30)
            return amount if unit == "month" else amount * 12
    return None


def build_product(
    *,
    product_id: str,
    title: str,
    brand: str | None,
    category_path: str,
    price: float,
    mrp: float,
    rating: float | None,
    rating_count: float | None,
    features: list[str],
    source: str,
) -> dict:
    """Put a product from either source into the same shape."""
    # The path looks like 'Electronics|...|SmartWatches': keep the first and last levels.
    levels = category_path.split("|")
    category = readable_category(levels[0])
    features = [text for text in map(clean_text, features) if text]
    return {
        "id": product_id,
        "title": clean_text(title),
        "brand": brand,
        "category": category,
        "subcategory": readable_category(levels[-1]),
        "price": price,
        "mrp": mrp,
        "rating": rating,
        "rating_count": None if rating_count is None else int(rating_count),
        "features": features,
        "return_window_days": RETURN_WINDOW_DAYS.get(category, DEFAULT_RETURN_WINDOW_DAYS),
        "warranty_months": find_warranty_months(features),
        "source": source,
    }


def load_real_products() -> tuple[list[dict], int]:
    """Read amazon.csv. Returns the products and how many duplicate rows were dropped."""
    rows = pd.read_csv(RAW_FILE)
    # Some listings were scraped twice. The copies are nearly identical, so keep the first.
    unique_rows = rows.drop_duplicates("product_id")

    # Only the fields named here are kept, so reviewer names and IDs never leave data/raw/.
    products = [
        build_product(
            product_id=row.product_id,
            title=row.product_name,
            brand=guess_brand(row.product_name),
            category_path=row.category,
            price=parse_number(row.discounted_price),
            mrp=parse_number(row.actual_price),
            rating=parse_number(row.rating),
            rating_count=parse_number(row.rating_count),
            features=row.about_product.split("|"),
            source="real",
        )
        for row in unique_rows.itertuples()
    ]

    # The same brand can appear as 'Philips' and 'PHILIPS': use the most common spelling.
    spellings = Counter(product["brand"] for product in products if product["brand"])
    preferred = {}
    for spelling, _ in spellings.most_common():
        preferred.setdefault(spelling.lower(), spelling)
    for product in products:
        if product["brand"]:
            product["brand"] = preferred[product["brand"].lower()]

    return products, len(rows) - len(unique_rows)


def load_synthetic_products() -> list[dict]:
    """Read the synthetic batches. Their values are already clean and only need reshaping."""
    products = []
    for path in sorted(SYNTHETIC_DIR.glob("batch_*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            products.append(
                build_product(
                    product_id=item["product_id"],
                    title=item["product_name"],
                    brand=item["brand"],
                    category_path=item["category"],
                    price=float(item["price"]),
                    mrp=float(item["mrp"]),
                    rating=item["rating"],
                    rating_count=item["rating_count"],
                    features=item["about_product"],
                    source=item["source"],
                )
            )
    return products


def check_products(products: list[dict]) -> None:
    """Stop before writing anything if a product would break the store."""
    ids = Counter(product["id"] for product in products)
    problems = [f"{product_id}: duplicate id" for product_id, n in ids.items() if n > 1]
    for product in products:
        price, mrp = product["price"], product["mrp"]
        if price is None or mrp is None or not 0 < price <= mrp:
            problems.append(f"{product['id']}: bad price {price} / mrp {mrp}")
        if not product["title"]:
            problems.append(f"{product['id']}: empty title")
    if problems:
        raise SystemExit("Products failed checks:\n" + "\n".join(problems))


def print_report(products: list[dict], duplicates: int) -> None:
    sources = Counter(product["source"] for product in products)
    print(f"Duplicate rows dropped : {duplicates}")
    print(f"Real products          : {sources['real']}")
    print(f"Synthetic products     : {sources['synthetic']}")
    print(f"Total written          : {len(products)}")
    print("\nMissing values (kept as null):")
    for field in ("brand", "rating", "rating_count", "warranty_months"):
        print(f"  {field:<16} {sum(product[field] is None for product in products)}")
    print("\nProducts per category:")
    for category, count in Counter(product["category"] for product in products).most_common():
        print(f"  {category:<24} {count}")


def main() -> None:
    real_products, duplicates = load_real_products()
    products = real_products + load_synthetic_products()
    check_products(products)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        for product in products:
            # ensure_ascii=False keeps characters like ₹ readable in the file.
            file.write(json.dumps(product, ensure_ascii=False) + "\n")

    print_report(products, duplicates)
    print(f"\nSaved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
