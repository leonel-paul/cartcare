"""Build one clean, English-only review list from the real and synthetic data.

Reads   data/raw/amazon.csv and data/synthetic/batch_*.jsonl
Writes  data/processed/reviews.jsonl (one review per line)

The two sources have different shapes:
- Real: up to 8 reviews per product, joined into one text that cannot be split reliably.
  Each product gets one review block, and only the unwanted sentences are removed from it.
- Synthetic: separate reviews. An unwanted review is dropped as a whole.

Run from backend/:  uv run python scripts/clean_reviews.py
"""

import json
import re
from collections import Counter
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
RAW_FILE = DATA_DIR / "raw" / "amazon.csv"
SYNTHETIC_DIR = DATA_DIR / "synthetic"
OUTPUT_FILE = DATA_DIR / "processed" / "reviews.jsonl"

MIN_WORDS = 3

# Image links end at the file extension, because the next review can follow without a space.
LINK = re.compile(r"https?://\S+?\.(?:jpe?g|png|gif)|https?://[^\s,]+", re.IGNORECASE)

# Letters of Indian scripts: Hindi, Bengali, Gujarati, Tamil, Telugu, Kannada, Malayalam, ...
INDIAN_SCRIPT = re.compile(r"[\u0900-\u0DFF]")

# Common Hindi words typed in English letters ("Hinglish"). Words that are also English,
# such as "me", "to", "hi" and "main", are left out so that English sentences are not removed.
HINGLISH_TEXT = """
    aacha aap acha achcha achha achhi achi accha acchi acche agar apke apne aur bada badhiya bahot
    bahut baki bekar bhai bhaut bhi bhot bht bhut bilkul bohot chahiye choti dikh diya gaya ghatia
    gya hai hain hota hote hoti hua hui iska iske isliye itna itne jada jarurat jata jyada ka kaam
    kafi kam kar karo karna karne karta karte ke khatam ki kiya ko koi kuch kya kyu kyuki lagta
    lakin lekin liye mein mera mere mujhe nahi nahin nhi paisa paise padti raha rahi rakha rha sab
    sabse sakte sath tha thi theek thik thoda thodi wala wale wali wasul yaar yeh zyada
"""
HINGLISH_WORDS = set(HINGLISH_TEXT.split())
# At least this share of a sentence's words must be Hinglish for it to be removed.
HINGLISH_SHARE = 0.2

# Sentences end at . ! ? or the Hindi full stop. Commas also separate the packed reviews,
# but a comma before a digit belongs to a number such as 1,099.
SENTENCE_BREAK = re.compile(r"(?<=[.!?।])\s+|(?<=[.!?।]),|,(?!\d)")


def find_words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def is_english(text: str) -> bool:
    """False for text in an Indian script or in Hinglish."""
    if INDIAN_SCRIPT.search(text):
        return False
    words = find_words(text)
    hinglish = sum(word in HINGLISH_WORDS for word in words)
    return hinglish == 0 or hinglish / len(words) < HINGLISH_SHARE


def clean_review_block(text: str, removed: Counter) -> str:
    """Remove links and non-English sentences from a product's joined reviews."""
    text, links = LINK.subn(" ", text)
    removed["links"] += links

    kept = []
    for sentence in SENTENCE_BREAK.split(text):
        sentence = " ".join(sentence.split())
        # Skip leftovers with no letters, digits or emojis, such as "-" or "..".
        if not re.search(r"[^\s\x21-\x2F\x3A-\x40\x5B-\x60\x7B-\x7E]", sentence):
            continue
        if not is_english(sentence):
            removed["non-English sentences"] += 1
            continue
        kept.append(sentence)

    # Put the commas back, except after a sentence that already ends with punctuation.
    return " ".join(s if s[-1] in ".!?" else s + "," for s in kept).rstrip(",")


def load_real_reviews(removed: Counter) -> list[dict]:
    """Read amazon.csv and return one review block per product."""
    rows = pd.read_csv(RAW_FILE).drop_duplicates("product_id")
    reviews = []
    for row in rows.itertuples():
        text = clean_review_block(row.review_content, removed)
        if len(find_words(text)) < MIN_WORDS:
            removed["real blocks left empty"] += 1
            continue
        reviews.append(
            {
                "id": f"{row.product_id}-R",
                "product_id": row.product_id,
                # The data has one average rating per product, not one per review.
                "rating": None,
                "title": None,
                "text": text,
                "source": "real",
            }
        )
    return reviews


def load_synthetic_reviews(removed: Counter) -> list[dict]:
    """Read the synthetic reviews, using the same language check as for the real ones."""
    reviews = []
    for path in sorted(SYNTHETIC_DIR.glob("batch_*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            product = json.loads(line)
            for review in product["reviews"]:
                text = " ".join(review["content"].split())
                if len(find_words(text)) < MIN_WORDS:
                    removed["synthetic reviews too short"] += 1
                    continue
                if not is_english(text):
                    removed["synthetic reviews not English"] += 1
                    continue
                reviews.append(
                    {
                        "id": review["review_id"],
                        "product_id": product["product_id"],
                        "rating": review["rating"],
                        "title": review["title"],
                        "text": text,
                        "source": product["source"],
                    }
                )
    return reviews


def print_report(reviews: list[dict], removed: Counter) -> None:
    sources = Counter(review["source"] for review in reviews)
    print("Removed:")
    for reason, count in removed.items():
        print(f"  {reason:<30} {count}")
    print("\nKept:")
    print(f"  {'real review blocks':<30} {sources['real']}  (one per product)")
    print(f"  {'synthetic reviews':<30} {sources['synthetic']}")
    print(f"  {'total':<30} {len(reviews)}")


def main() -> None:
    removed = Counter()
    reviews = load_real_reviews(removed) + load_synthetic_reviews(removed)

    if len({review["id"] for review in reviews}) != len(reviews):
        raise SystemExit("Some review IDs are used more than once.")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        for review in reviews:
            file.write(json.dumps(review, ensure_ascii=False) + "\n")

    print_report(reviews, removed)
    print(f"\nSaved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
