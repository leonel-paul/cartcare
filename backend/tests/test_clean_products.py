"""Tests for the product helpers that read values out of messy text."""

import pytest
from clean_products import check_products, find_warranty_months, guess_brand, parse_number


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("₹1,099", 1099),
        ("24,269", 24269),
        ("₹57.89", 57.89),
        ("|", None),  # broken rating found in the raw data
        (float("nan"), None),  # how pandas reads an empty cell
    ],
)
def test_parse_number(text, expected):
    assert parse_number(text) == expected


@pytest.mark.parametrize(
    ("feature", "months"),
    [
        ("1 year manufacturer warranty", 12),
        ("6-Months Limited Warranty", 6),
        ("Warranty: 2 years on product", 24),
        ("2 years warranty on product, 5 years on motor", 24),
        ("Warranty: 5 years on inner tank & 1 year comprehensive warranty", 12),
        # Nothing the agent could safely promise for the whole product:
        ("5 years warranty on motor", None),
        ("Warranty: No Warranty", None),
        ("1 User Manual, 1 Warranty Card", None),
        ("Battery lasts 2 years", None),
    ],
)
def test_find_warranty_months(feature, months):
    assert find_warranty_months([feature]) == months


@pytest.mark.parametrize(
    ("title", "brand"),
    [
        ("Wayona Nylon Braided USB Cable", "Wayona"),
        ("Amazon Brand - Solimo Fast Charger", "Solimo"),
        ("Universal Remote Control for TV", None),
    ],
)
def test_guess_brand(title, brand):
    assert guess_brand(title) == brand


@pytest.mark.parametrize(
    "products",
    [
        [{"id": "A", "title": "Cable", "price": 200, "mrp": 100}],  # price above MRP
        [{"id": "A", "title": "Cable", "price": None, "mrp": 100}],
        [{"id": "A", "title": "", "price": 50, "mrp": 100}],
        [{"id": "A", "title": "Cable", "price": 50, "mrp": 100}] * 2,  # same ID twice
    ],
)
def test_bad_products_stop_the_script(products):
    with pytest.raises(SystemExit):
        check_products(products)
