"""Generate made-up customers, orders and deliveries for the store.

Reads   data/processed/products.jsonl and data/raw/Amazon Sale Report.csv
Writes  data/processed/: pincodes, customers, orders, order_items, tracking_events (.jsonl)

Only pincodes, cities and overall patterns come from the sale report. No order is copied from it.
The first few customers are demo customers with a planned story (see DEMO_ORDERS).

Dates count back from today, so that "delivered 3 days ago" is true on the day you run it.
The same SEED on the same day always gives the same data.

Run from backend/:  uv run python scripts/generate_store_data.py
"""

import json
import random
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import pandas as pd
from faker import Faker

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
PRODUCTS_FILE = DATA_DIR / "processed" / "products.jsonl"
SALE_REPORT_FILE = DATA_DIR / "raw" / "Amazon Sale Report.csv"
OUTPUT_DIR = DATA_DIR / "processed"

# ---- Settings you can change ----
SEED = 42
CUSTOMER_COUNT = 2_000
ORDER_COUNT = 10_000
PINCODE_COUNT = 1_500  # the most used pincodes, about 75% of the report's orders
DAYS_OF_HISTORY = 365

CANCELLED_SHARE = 0.14  # from the sale report
RETURNED_SHARE = 0.015  # from the sale report
LATE_SHARE = 0.10  # our choice, the report has no delivery dates
OTHER_ADDRESS_SHARE = 0.10  # our choice: orders sent somewhere else, such as a gift
PRICE_CHANGED_SHARE = 0.20  # our choice: items bought at an older price

# The keys are the possible values, the numbers are how often each one is picked.
PAYMENT_METHODS = {"UPI": 55, "COD": 30, "CARD": 15}  # our choice, not in the report
ITEMS_PER_ORDER = {1: 90, 2: 8, 3: 2}  # our choice, a little more than the report
QUANTITIES = {1: 95, 2: 4, 3: 1}

IST = timezone(timedelta(hours=5, minutes=30))
WAREHOUSE = "Bhiwandi"  # a town near Mumbai with many real warehouses
FIRST_ORDER_ID = 1001

METRO_CITIES = {
    "Bengaluru", "Chennai", "Hyderabad", "Kolkata", "Mumbai", "New Delhi", "Pune",
}  # fmt: skip
REMOTE_STATES = {
    "Andaman & Nicobar", "Arunachal Pradesh", "Assam", "Jammu & Kashmir", "Ladakh", "Lakshadweep",
    "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Sikkim", "Tripura",
}  # fmt: skip

# Each demo customer has one order. Dates are in days before today, None means "not yet".
DEMO_ORDERS = [
    {   # COD order that should have arrived 4 days ago
        "name": "Priya Sharma", "pincode": "560037", "product_id": "SYN-0013", "payment": "COD",
        "placed": 7, "shipped": 6, "promised": 4, "delivered": None,
    },
    {   # Phone that can still be returned (7-day window)
        "name": "Arjun Nair", "pincode": "600100", "product_id": "SYN-0008", "payment": "CARD",
        "placed": 6, "shipped": 5, "promised": 3, "delivered": 3,
    },
    {   # Not shipped yet, so it can be cancelled
        "name": "Meera Patel", "pincode": "400101", "product_id": "SYN-0015", "payment": "UPI",
        "placed": 1, "shipped": None, "promised": -2, "delivered": None,
    },
    {   # TV for ₹24,999: a refund above ₹2,000 needs staff approval
        "name": "Rahul Verma", "pincode": "500072", "product_id": "SYN-0010", "payment": "UPI",
        "placed": 5, "shipped": 4, "promised": 2, "delivered": 2,
    },
    {   # Small refund, below the ₹2,000 limit
        "name": "Sneha Kulkarni", "pincode": "411057", "product_id": "SYN-0025", "payment": "UPI",
        "placed": 5, "shipped": 4, "promised": 2, "delivered": 2,
    },
    {   # Too late to return: the 7-day window has closed
        "name": "Vikram Singh", "pincode": "110092", "product_id": "SYN-0006", "payment": "CARD",
        "placed": 23, "shipped": 22, "promised": 20, "delivered": 20,
    },
]  # fmt: skip


# ---- Small helpers ----


def pick(choices: dict):
    """Pick one key at random. Keys with a bigger number are picked more often."""
    return random.choices(list(choices), weights=choices.values())[0]


def random_time(day: date, first_hour: int, last_hour: int) -> datetime:
    """A random moment on the given day, from first_hour:00 to last_hour:59 Indian time."""
    clock = time(random.randint(first_hour, last_hour), random.randint(0, 59))
    return datetime.combine(day, clock, tzinfo=IST)


# ---- Pincodes and customers ----


def build_pincodes(report: pd.DataFrame) -> tuple[list[dict], list[int]]:
    """Return the most used pincodes, and how many orders the report has for each one."""
    rows = report[["ship-postal-code", "ship-city", "ship-state"]].dropna()
    rows = pd.DataFrame(
        {
            "pincode": rows["ship-postal-code"].astype(int).astype(str),
            # "AVINASHI, TIRUPUR" -> "Tirupur"
            "city": rows["ship-city"].str.split(",").str[-1].str.strip().str.title(),
            "state": rows["ship-state"].str.strip().str.title(),
        }
    )
    rows["state"] = rows["state"].replace({"Dadra And Nagar": "Dadra & Nagar Haveli"})

    # Customers typed the city by hand, so use the most common spelling for each pincode.
    top = rows.groupby("pincode").agg(
        orders=("pincode", "size"),
        city=("city", lambda names: names.mode()[0]),
        state=("state", lambda names: names.mode()[0]),
    )
    top = top.reset_index().sort_values(["orders", "pincode"], ascending=[False, True])
    top = top.head(PINCODE_COUNT)

    demo_pincodes = {demo["pincode"] for demo in DEMO_ORDERS}
    pincodes = []
    for row in top.itertuples():
        remote = row.state in REMOTE_STATES
        if row.city in METRO_CITIES:
            delivery_days = 2
        elif remote:
            delivery_days = random.randint(6, 8)
        else:
            delivery_days = random.randint(3, 5)
        # COD is offered in about 9 of 10 pincodes, but only half of the remote ones.
        cod_available = random.random() < (0.5 if remote else 0.9)
        pincodes.append(
            {
                "pincode": row.pincode,
                "city": row.city,
                "state": row.state,
                "delivery_days": delivery_days,
                "cod_available": cod_available or row.pincode in demo_pincodes,
            }
        )
    return pincodes, top["orders"].tolist()


def make_customer(customer_id: int, name: str, place: dict) -> dict:
    return {
        "id": customer_id,
        "name": name,
        # example.com is reserved for examples, so these addresses can never be real.
        "email": f"{name.lower().replace(' ', '.')}{customer_id}@example.com",
        # Indian mobile numbers start with 6-9. Starting with 5 means nobody owns this number.
        "phone": f"+9155500{customer_id:05d}",
        "city": place["city"],
        "state": place["state"],
        "pincode": place["pincode"],
    }


def build_customers(pincodes: list[dict], weights: list[int]) -> list[dict]:
    """Demo customers first, then random ones, with more of them in the busier pincodes."""
    by_pincode = {place["pincode"]: place for place in pincodes}
    people = [(demo["name"], by_pincode[demo["pincode"]]) for demo in DEMO_ORDERS]

    fake = Faker("en_IN")
    places = random.choices(pincodes, weights=weights, k=CUSTOMER_COUNT - len(people))
    people += [(f"{fake.first_name()} {fake.last_name()}", place) for place in places]
    return [make_customer(number, name, place) for number, (name, place) in enumerate(people, 1)]


# ---- Orders ----


def plan_delivery(placed_at: datetime, delivery_days: int, city: str, window: int):
    """Decide what happens to an order. Returns the promised date and a list of steps.

    A step is (time, order status after it, event text, location). The steps can be in the
    future; add_order() keeps only the ones that have already happened.
    """
    promised_by = placed_at.date() + timedelta(days=delivery_days + 1)
    steps = [(placed_at, "PLACED", "Order placed", WAREHOUSE)]

    outcome = random.random()
    if outcome < CANCELLED_SHARE:
        cancelled_at = placed_at + timedelta(minutes=random.randint(10, 20 * 60))
        steps.append((cancelled_at, "CANCELLED", "Order cancelled", WAREHOUSE))
        return promised_by, steps

    if random.random() < LATE_SHARE:
        delivery_day = promised_by + timedelta(days=random.randint(1, 5))
    else:
        delivery_day = promised_by - timedelta(days=random.randint(0, 1))

    # Shipped at most 30 hours after the order, always before the morning of delivery.
    shipped_at = placed_at + timedelta(minutes=random.randint(4 * 60, 30 * 60))
    out_at = random_time(delivery_day, 8, 9)
    delivered_at = random_time(delivery_day, 11, 20)
    steps += [
        (shipped_at, "SHIPPED", "Shipped", WAREHOUSE),
        (shipped_at + (out_at - shipped_at) / 2, "SHIPPED", "Reached delivery hub", city),
        (out_at, "SHIPPED", "Out for delivery", city),
        (delivered_at, "DELIVERED", "Delivered", city),
    ]

    if outcome < CANCELLED_SHARE + RETURNED_SHARE:
        returned_at = delivered_at + timedelta(days=random.randint(1, window - 1))
        steps.append((returned_at, "RETURNED", "Return picked up", city))
    return promised_by, steps


def add_order(
    data: dict, customer: dict, place: dict, payment: str, promised_by, steps, items, now
) -> None:
    """Add one order, its items and its tracking events to the data.

    items is a list of (product, quantity, price paid for one).
    """
    order_id = FIRST_ORDER_ID + len(data["orders"])
    happened = [step for step in steps if step[0] < now]
    # When each status was reached first. "SHIPPED" is also the status of the later steps.
    reached = {}
    for at, status, _, _ in happened:
        reached.setdefault(status, at)

    data["orders"].append(
        {
            "id": order_id,
            "customer_id": customer["id"],
            "status": happened[-1][1],
            "payment_method": payment,
            "total": round(sum(qty * price for _, qty, price in items), 2),
            "placed_at": reached["PLACED"].isoformat(),
            "shipped_at": reached["SHIPPED"].isoformat() if "SHIPPED" in reached else None,
            "promised_by": promised_by.isoformat(),
            "delivered_at": reached["DELIVERED"].isoformat() if "DELIVERED" in reached else None,
            "ship_pincode": place["pincode"],
        }
    )
    for product, qty, price in items:
        data["order_items"].append(
            {"order_id": order_id, "product_id": product["id"], "qty": qty, "unit_price": price}
        )
    for at, _, event, location in happened:
        data["tracking_events"].append(
            {
                "id": len(data["tracking_events"]) + 1,
                "order_id": order_id,
                "ts": at.isoformat(),
                "location": location,
                "event": event,
            }
        )


def add_demo_orders(data: dict, products: list[dict], now: datetime) -> None:
    """Add the planned orders from DEMO_ORDERS."""
    by_id = {product["id"]: product for product in products}
    by_pincode = {place["pincode"]: place for place in data["pincodes"]}
    today = now.date()

    # The demo customers come first in the list, in the same order as DEMO_ORDERS.
    for customer, demo in zip(data["customers"], DEMO_ORDERS, strict=False):

        def at(days_ago: int, hour: int) -> datetime:
            return datetime.combine(today - timedelta(days=days_ago), time(hour), tzinfo=IST)

        city = customer["city"]
        steps = [(at(demo["placed"], 10), "PLACED", "Order placed", WAREHOUSE)]
        if demo["shipped"] is not None:
            hub_day = demo["shipped"] - 1
            steps += [
                (at(demo["shipped"], 9), "SHIPPED", "Shipped", WAREHOUSE),
                (at(hub_day, 7), "SHIPPED", "Reached delivery hub", city),
            ]
        if demo["delivered"] is not None:
            steps += [
                (at(demo["delivered"], 9), "SHIPPED", "Out for delivery", city),
                (at(demo["delivered"], 14), "DELIVERED", "Delivered", city),
            ]

        product = by_id[demo["product_id"]]
        promised_by = today - timedelta(days=demo["promised"])
        place = by_pincode[demo["pincode"]]
        items = [(product, 1, product["price"])]
        add_order(data, customer, place, demo["payment"], promised_by, steps, items, now)


def pick_items(products: list[dict], weights: list[float]) -> list[tuple]:
    """Pick the products of one order, with the quantity and the price paid for each."""
    wanted = pick(ITEMS_PER_ORDER)
    chosen = {}  # by product ID, because a product can be in an order only once
    while len(chosen) < wanted:
        product = random.choices(products, weights=weights)[0]
        chosen[product["id"]] = product

    items = []
    for product in chosen.values():
        price = product["price"]
        if random.random() < PRICE_CHANGED_SHARE:
            # The price was a little different at the time, but never above the MRP.
            price = min(round(price * random.uniform(0.9, 1.1), 2), product["mrp"])
        items.append((product, pick(QUANTITIES), price))
    return items


def add_random_orders(
    data: dict, products: list[dict], pincode_weights: list[int], now: datetime
) -> None:
    """Fill up to ORDER_COUNT orders, oldest first."""
    by_pincode = {place["pincode"]: place for place in data["pincodes"]}
    customers = data["customers"][len(DEMO_ORDERS) :]  # demo customers keep only their own order
    # Products with more ratings sell more. The square root keeps a few from selling everything.
    product_weights = [(product["rating_count"] or 1) ** 0.5 for product in products]

    minutes = DAYS_OF_HISTORY * 24 * 60
    count = ORDER_COUNT - len(data["orders"])
    placed_times = sorted(now - timedelta(minutes=random.randint(1, minutes)) for _ in range(count))

    for placed_at in placed_times:
        customer = random.choice(customers)
        place = by_pincode[customer["pincode"]]
        if random.random() < OTHER_ADDRESS_SHARE:
            place = random.choices(data["pincodes"], weights=pincode_weights)[0]

        payment = pick(PAYMENT_METHODS)
        if payment == "COD" and not place["cod_available"]:
            payment = "UPI"

        items = pick_items(products, product_weights)
        window = min(product["return_window_days"] for product, _, _ in items)
        promised_by, steps = plan_delivery(placed_at, place["delivery_days"], place["city"], window)
        add_order(data, customer, place, payment, promised_by, steps, items, now)


# ---- Checks and output ----


def find_problems(data: dict, products: list[dict]) -> list[str]:
    """Check that the generated data makes sense. Returns a list of problems."""
    problems = []
    customer_ids = {customer["id"] for customer in data["customers"]}
    product_ids = {product["id"] for product in products}
    pincodes = {place["pincode"]: place for place in data["pincodes"]}

    if len({customer["email"] for customer in data["customers"]}) != len(data["customers"]):
        problems.append("Some customers share an email")

    item_totals = Counter()
    for item in data["order_items"]:
        item_totals[item["order_id"]] += item["qty"] * item["unit_price"]
        if item["product_id"] not in product_ids:
            problems.append(f"Order {item['order_id']}: unknown product {item['product_id']}")

    for order in data["orders"]:
        name = f"Order {order['id']}"
        placed, shipped, delivered = (
            datetime.fromisoformat(order[field]) if order[field] else None
            for field in ("placed_at", "shipped_at", "delivered_at")
        )
        if order["customer_id"] not in customer_ids:
            problems.append(f"{name}: unknown customer")
        if abs(item_totals[order["id"]] - order["total"]) > 0.01:
            problems.append(f"{name}: total does not match its items")
        if shipped and shipped < placed:
            problems.append(f"{name}: shipped before it was placed")
        if delivered and (not shipped or delivered < shipped):
            problems.append(f"{name}: delivered before it was shipped")
        if (order["status"] in ("DELIVERED", "RETURNED")) != bool(delivered):
            problems.append(f"{name}: status and delivery date do not agree")
        if order["status"] in ("PLACED", "CANCELLED") and shipped:
            problems.append(f"{name}: {order['status']} but has a shipping date")
        if (
            order["payment_method"] == "COD"
            and not pincodes[order["ship_pincode"]]["cod_available"]
        ):
            problems.append(f"{name}: COD is not available at its pincode")
    return problems


def print_report(data: dict, today: date) -> None:
    orders = data["orders"]
    print("Rows:")
    for name, rows in data.items():
        print(f"  {name:<18} {len(rows)}")
    for field in ("status", "payment_method"):
        print(f"\nOrders by {field}:")
        for value, count in Counter(order[field] for order in orders).most_common():
            print(f"  {value:<18} {count:>6}  {count / len(orders):.1%}")

    late = sum(o["status"] == "SHIPPED" and o["promised_by"] < today.isoformat() for o in orders)
    print(f"\nLate and still on the way: {late}")
    print("\nDemo customers:")
    for customer, order in zip(data["customers"], orders[: len(DEMO_ORDERS)], strict=False):
        print(f"  {customer['name']:<18} order {order['id']}  {order['status']}")


def main() -> None:
    for path in (PRODUCTS_FILE, SALE_REPORT_FILE):
        if not path.exists():
            raise SystemExit(f"Missing {path}. See scripts/README.md for how to create it.")

    random.seed(SEED)
    Faker.seed(SEED)
    today = datetime.now(IST).date()
    # The data stops at midnight, so nothing is dated later than the moment you run this.
    now = datetime.combine(today, time(0), tzinfo=IST)

    lines = PRODUCTS_FILE.read_text(encoding="utf-8").splitlines()
    products = [json.loads(line) for line in lines]
    report = pd.read_csv(SALE_REPORT_FILE, low_memory=False)

    pincodes, weights = build_pincodes(report)
    data = {
        "pincodes": pincodes,
        "customers": build_customers(pincodes, weights),
        "orders": [],
        "order_items": [],
        "tracking_events": [],
    }
    add_demo_orders(data, products, now)
    add_random_orders(data, products, weights, now)

    problems = find_problems(data, products)
    if problems:
        print("\n".join(problems[:20]))
        raise SystemExit(f"{len(problems)} problems found, nothing was saved.")

    for name, rows in data.items():
        with (OUTPUT_DIR / f"{name}.jsonl").open("w", encoding="utf-8") as file:
            for row in rows:
                file.write(json.dumps(row, ensure_ascii=False) + "\n")

    print_report(data, today)
    print(f"\nSaved to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
