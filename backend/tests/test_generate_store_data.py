"""Tests for the store data generator. They use a small made-up store and write no files."""

import random
from datetime import datetime

import generate_store_data as gen
import pandas as pd
import pytest
from faker import Faker

NOW = datetime(2026, 1, 31, tzinfo=gen.IST)


@pytest.fixture(scope="module")
def store():
    """300 customers and 3,000 orders, built from a tiny sale report and product list."""
    random.seed(1)
    Faker.seed(1)
    # The demo pincodes, one remote pincode and one with two place names in the city.
    places = [(demo["pincode"], "MUMBAI", "MAHARASHTRA") for demo in gen.DEMO_ORDERS]
    places += [("795001", "IMPHAL", "MANIPUR"), ("641654", "AVINASHI, TIRUPUR", "TAMIL NADU")]
    report = pd.DataFrame(places, columns=["ship-postal-code", "ship-city", "ship-state"])
    ids = [demo["product_id"] for demo in gen.DEMO_ORDERS] + ["A", "B", "C"]
    products = [
        {"id": i, "price": 499.5, "mrp": 520.0, "rating_count": 10, "return_window_days": 7}
        for i in ids
    ]
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(gen, "CUSTOMER_COUNT", 300)
        patch.setattr(gen, "ORDER_COUNT", 3_000)
        pincodes, weights = gen.build_pincodes(report)
        data = {"pincodes": pincodes, "customers": gen.build_customers(pincodes, weights)}
        data |= {"orders": [], "order_items": [], "tracking_events": []}
        gen.add_demo_orders(data, products, NOW)
        gen.add_random_orders(data, products, weights, NOW)
    return data, products


def test_data_makes_sense(store):
    data, products = store
    assert len(data["customers"]) == 300
    assert len(data["orders"]) == 3_000
    assert gen.find_problems(data, products) == []


def test_tracking_events_are_in_order_and_not_in_the_future(store):
    data, _ = store
    last_seen = {}
    for event in data["tracking_events"]:
        at = datetime.fromisoformat(event["ts"])
        assert at < NOW
        assert at > last_seen.get(event["order_id"], datetime.min.replace(tzinfo=gen.IST))
        last_seen[event["order_id"]] = at


def test_price_paid_is_never_above_mrp(store):
    data, _ = store
    assert all(item["unit_price"] <= 520.0 for item in data["order_items"])


def test_city_with_two_names_keeps_the_last_one(store):
    data, _ = store
    cities = {place["pincode"]: place["city"] for place in data["pincodes"]}
    assert cities["641654"] == "Tirupur"


def test_demo_orders_tell_the_planned_stories(store):
    data, _ = store
    late, phone, unshipped, tv, charger, expired = data["orders"][:6]
    assert (late["status"], late["payment_method"]) == ("SHIPPED", "COD")
    assert late["promised_by"] == "2026-01-27"  # 4 days before NOW
    assert phone["delivered_at"].startswith("2026-01-28")  # 3 days before NOW
    assert (unshipped["status"], unshipped["shipped_at"]) == ("PLACED", None)
    assert (tv["status"], charger["status"]) == ("DELIVERED", "DELIVERED")
    assert expired["delivered_at"].startswith("2026-01-11")  # 20 days before NOW


@pytest.mark.parametrize(
    ("field", "value", "problem"),
    [
        ("total", 1.0, "total does not match"),
        ("customer_id", 999_999, "unknown customer"),
        ("delivered_at", None, "do not agree"),
        ("shipped_at", "2020-01-01T00:00:00+05:30", "shipped before it was placed"),
    ],
)
def test_find_problems_notices_broken_orders(store, field, value, problem):
    data, products = store
    broken = next(o for o in data["orders"] if o["status"] == "DELIVERED") | {field: value}
    orders = [broken if o["id"] == broken["id"] else o for o in data["orders"]]
    assert any(problem in text for text in gen.find_problems(data | {"orders": orders}, products))
