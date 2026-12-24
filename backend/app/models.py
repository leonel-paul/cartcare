from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


# CHECK rules go in __table_args__: Alembic leaves them out of the migration when they are
# written inside mapped_column().
class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (CheckConstraint("source IN ('real', 'synthetic')", name="product_source"),)

    id: Mapped[str] = mapped_column(primary_key=True)
    title: Mapped[str]
    brand: Mapped[str | None]
    category: Mapped[str] = mapped_column(index=True)
    subcategory: Mapped[str]
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    mrp: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    rating: Mapped[Decimal | None] = mapped_column(Numeric(2, 1))
    rating_count: Mapped[int | None]
    features: Mapped[list[str]] = mapped_column(JSONB)
    return_window_days: Mapped[int]
    warranty_months: Mapped[int | None]
    source: Mapped[str]


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (
        CheckConstraint("rating BETWEEN 1 AND 5", name="rating_range"),
        CheckConstraint("source IN ('real', 'synthetic')", name="review_source"),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), index=True)
    rating: Mapped[int | None]
    title: Mapped[str | None]
    text: Mapped[str]
    source: Mapped[str]


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)
    phone: Mapped[str]
    city: Mapped[str]
    state: Mapped[str]
    pincode: Mapped[str]


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint("payment_method IN ('COD', 'UPI', 'CARD')", name="payment_method_allowed"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), index=True)
    status: Mapped[str]
    payment_method: Mapped[str]
    total: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    placed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    shipped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    promised_by: Mapped[date]
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ship_pincode: Mapped[str]


class OrderItem(Base):
    __tablename__ = "order_items"
    __table_args__ = (CheckConstraint("qty > 0", name="orderitem_qty"),)

    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), primary_key=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), primary_key=True)
    qty: Mapped[int]
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))


class TrackingEvent(Base):
    __tablename__ = "tracking_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    location: Mapped[str]
    event: Mapped[str]


class ServiceablePincode(Base):
    __tablename__ = "serviceable_pincodes"
    __table_args__ = (CheckConstraint("delivery_days > 0", name="delivery_days_positive"),)

    pincode: Mapped[str] = mapped_column(primary_key=True)
    city: Mapped[str]
    state: Mapped[str]
    delivery_days: Mapped[int]
    cod_available: Mapped[bool]
