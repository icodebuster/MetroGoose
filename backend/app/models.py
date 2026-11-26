"""Database tables.

Three groups:
  people and access    member, app_user
  bank                 bank_account, document, category, merchant, rule, bank_transaction, transaction_item
  receipts             retailer, store, product_category, product, invoice, invoice_item, invoice_discount
  planning             recurring_bill, income_source, setting

Money is numeric(12,2). Expenses are negative amounts on bank_transaction, exactly as the bank prints them.
"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

Money = Numeric(12, 2)

# category.kind, copied onto bank_transaction.flow so totals never need a join
FLOWS = ("income", "expense", "savings_in", "savings_out", "transfer")
NATURES = ("fixed", "variable", "one_time", "recurring", "savings", "transfer")


class Member(Base):
    """A person in the household."""

    __tablename__ = "member"
    id: Mapped[int] = mapped_column(primary_key=True)
    display_name: Mapped[str] = mapped_column(String(80), unique=True)
    full_name: Mapped[str | None] = mapped_column(String(160))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class User(Base):
    """A sign-in. Linked to a member so 'my account' filters can work later."""

    __tablename__ = "app_user"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    display_name: Mapped[str] = mapped_column(String(80))
    password_hash: Mapped[str] = mapped_column(String(255))
    member_id: Mapped[int | None] = mapped_column(ForeignKey("member.id"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_login_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))


class BankAccount(Base):
    __tablename__ = "bank_account"
    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("member.id"))
    bank: Mapped[str] = mapped_column(String(80), default="CommBank")
    account_type: Mapped[str | None] = mapped_column(String(80))
    holder_name: Mapped[str | None] = mapped_column(String(160))
    bsb: Mapped[str | None] = mapped_column(String(10))
    number_last4: Mapped[str] = mapped_column(String(4), unique=True)
    covered_from: Mapped[dt.date | None] = mapped_column(Date)
    covered_to: Mapped[dt.date | None] = mapped_column(Date)  # how far the loaded statements go
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    member: Mapped[Member] = relationship()


class Document(Base):
    """One uploaded PDF and what happened to it. Doubles as the import log."""

    __tablename__ = "document"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(20))  # bank_statement | receipt | unknown
    file_name: Mapped[str] = mapped_column(String(255))
    file_sha256: Mapped[str] = mapped_column(String(64), unique=True)
    storage_key: Mapped[str | None] = mapped_column(String(500))
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20))  # imported | rejected
    message: Mapped[str | None] = mapped_column(Text)
    account_id: Mapped[int | None] = mapped_column(ForeignKey("bank_account.id"))
    retailer_id: Mapped[int | None] = mapped_column(ForeignKey("retailer.id"))
    period_from: Mapped[dt.date | None] = mapped_column(Date)
    period_to: Mapped[dt.date | None] = mapped_column(Date)
    rows_total: Mapped[int] = mapped_column(Integer, default=0)
    rows_new: Mapped[int] = mapped_column(Integer, default=0)
    rows_duplicate: Mapped[int] = mapped_column(Integer, default=0)
    uploaded_by_id: Mapped[int | None] = mapped_column(ForeignKey("app_user.id"))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    raw_text: Mapped[str | None] = mapped_column(Text, deferred=True)

    account: Mapped[BankAccount | None] = relationship()


class Category(Base):
    """Where a bank transaction goes. kind says which side of the ledger it is on."""

    __tablename__ = "category"
    id: Mapped[int] = mapped_column(primary_key=True)
    # Built-in categories carry a key (groceries, salary, uncategorised...). The code finds them by key, so their names can change.
    key: Mapped[str | None] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    kind: Mapped[str] = mapped_column(String(20))  # one of FLOWS
    default_nature: Mapped[str] = mapped_column(String(20), default="variable")
    tone: Mapped[str | None] = mapped_column(String(20))  # chart colour hint
    sort_order: Mapped[int] = mapped_column(Integer, default=100)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False)  # built-in categories cannot be deleted
    description: Mapped[str | None] = mapped_column(String(255))


class Merchant(Base):
    """A clean name for whoever is on the other side of a transaction."""

    __tablename__ = "merchant"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("category.id"))  # usual category
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    category: Mapped[Category | None] = relationship()


class Rule(Base):
    """A tagging rule: when the bank description contains the keyword, tag the row this way.

    Rules are tried in priority order and the first match wins. A rule can be limited to money in
    or money out, to descriptions that also contain a second keyword, and to dates up to date_to.
    """

    __tablename__ = "rule"
    id: Mapped[int] = mapped_column(primary_key=True)
    priority: Mapped[int] = mapped_column(Integer, default=500)
    keyword: Mapped[str] = mapped_column(String(160))  # stored upper case
    keyword2: Mapped[str | None] = mapped_column(String(160))
    direction: Mapped[str] = mapped_column(String(10), default="any")  # any | credit | debit
    date_to: Mapped[dt.date | None] = mapped_column(Date)
    merchant_id: Mapped[int] = mapped_column(ForeignKey("merchant.id"))
    category_id: Mapped[int] = mapped_column(ForeignKey("category.id"))
    subcategory: Mapped[str | None] = mapped_column(String(160))
    nature: Mapped[str] = mapped_column(String(20), default="variable")
    frequency: Mapped[str] = mapped_column(String(20), default="Ad hoc")
    source: Mapped[str] = mapped_column(String(10), default="seed")  # seed | user | ai
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    merchant: Mapped[Merchant] = relationship()
    category: Mapped[Category] = relationship()

    __table_args__ = (Index("ix_rule_priority", "priority", "id"),)


class BankTransaction(Base):
    __tablename__ = "bank_transaction"
    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("bank_account.id"))
    document_id: Mapped[int | None] = mapped_column(ForeignKey("document.id"))
    posted_on: Mapped[dt.date] = mapped_column(Date)
    value_date: Mapped[dt.date | None] = mapped_column(Date)  # when the card was used, if printed
    seq: Mapped[int] = mapped_column(Integer, default=0)  # order within the day, oldest first
    description: Mapped[str] = mapped_column(String(500))
    amount: Mapped[Decimal] = mapped_column(Money)  # negative = money out
    balance: Mapped[Decimal] = mapped_column(Money)
    merchant_id: Mapped[int | None] = mapped_column(ForeignKey("merchant.id"))
    category_id: Mapped[int] = mapped_column(ForeignKey("category.id"))
    flow: Mapped[str] = mapped_column(String(20))  # copy of category.kind
    subcategory: Mapped[str | None] = mapped_column(String(160))
    nature: Mapped[str] = mapped_column(String(20), default="variable")
    frequency: Mapped[str] = mapped_column(String(20), default="Ad hoc")
    categorised_by: Mapped[str] = mapped_column(String(10), default="rule")  # rule | ai | user | none
    review_status: Mapped[str] = mapped_column(String(20), default="ok")  # ok | needs_review
    ai_confidence: Mapped[float | None] = mapped_column(Float)
    ai_reason: Mapped[str | None] = mapped_column(String(500))
    ai_keyword: Mapped[str | None] = mapped_column(String(160))  # the description fragment the AI suggests as a rule
    note: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    account: Mapped[BankAccount] = relationship()
    merchant: Mapped[Merchant | None] = relationship()
    category: Mapped[Category] = relationship()
    invoice: Mapped[Invoice | None] = relationship(back_populates="bank_transaction", uselist=False)
    items: Mapped[list[TransactionItem]] = relationship(back_populates="transaction", cascade="all, delete-orphan", order_by="TransactionItem.line_no")

    __table_args__ = (
        Index("ix_txn_account_date", "account_id", "posted_on", "seq"),
        Index("ix_txn_category", "category_id"),
        Index("ix_txn_merchant", "merchant_id"),
    )


class TransactionItem(Base):
    """One thing bought inside a single bank payment, entered by hand.

    An Amazon payment of $481.86 may be a chair, plates and bed sheets. Each item carries its own
    category, so totals by category stay right. Items never add up to more than the payment; any
    part left over stays in the transaction's own category.
    """

    __tablename__ = "transaction_item"
    id: Mapped[int] = mapped_column(primary_key=True)
    transaction_id: Mapped[int] = mapped_column(ForeignKey("bank_transaction.id", ondelete="CASCADE"))
    line_no: Mapped[int] = mapped_column(Integer, default=1)
    description: Mapped[str] = mapped_column(String(200))
    amount: Mapped[Decimal] = mapped_column(Money)  # positive dollars
    category_id: Mapped[int] = mapped_column(ForeignKey("category.id"))
    subcategory: Mapped[str | None] = mapped_column(String(160))
    nature: Mapped[str] = mapped_column(String(20), default="variable")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    transaction: Mapped[BankTransaction] = relationship(back_populates="items")
    category: Mapped[Category] = relationship()
    __table_args__ = (Index("ix_txn_item_txn", "transaction_id", "line_no"),)


# ---------------------------------------------------------------- receipts


class Retailer(Base):
    __tablename__ = "retailer"
    id: Mapped[int] = mapped_column(primary_key=True)
    retailer_name: Mapped[str] = mapped_column(String(120), unique=True)
    legal_name: Mapped[str | None] = mapped_column(String(200))
    abn: Mapped[str | None] = mapped_column(String(20))
    website: Mapped[str | None] = mapped_column(String(120))
    merchant_id: Mapped[int | None] = mapped_column(ForeignKey("merchant.id"))  # the same shop on bank statements


class Store(Base):
    __tablename__ = "store"
    id: Mapped[int] = mapped_column(primary_key=True)
    retailer_id: Mapped[int] = mapped_column(ForeignKey("retailer.id"))
    store_number: Mapped[str] = mapped_column(String(20))
    store_name_printed: Mapped[str | None] = mapped_column(String(120))
    store_name: Mapped[str] = mapped_column(String(160))
    phone: Mapped[str | None] = mapped_column(String(30))
    address: Mapped[str | None] = mapped_column(String(200))
    suburb: Mapped[str | None] = mapped_column(String(80))
    state: Mapped[str | None] = mapped_column(String(10))
    postcode: Mapped[str | None] = mapped_column(String(10))
    __table_args__ = (UniqueConstraint("retailer_id", "store_number"),)


class ProductCategory(Base):
    """Group > category > subcategory for things bought on a receipt (food, cleaning, toiletries...)."""

    __tablename__ = "product_category"
    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(40), unique=True)
    group_name: Mapped[str] = mapped_column(String(80))
    category_name: Mapped[str] = mapped_column(String(80))
    subcategory_name: Mapped[str] = mapped_column(String(80))
    is_essential: Mapped[bool] = mapped_column(Boolean, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class Product(Base):
    """One printed receipt name and size, with the everyday name, brand and category given to it."""

    __tablename__ = "product"
    id: Mapped[int] = mapped_column(primary_key=True)
    retailer_id: Mapped[int] = mapped_column(ForeignKey("retailer.id"))
    receipt_name: Mapped[str] = mapped_column(String(160))
    size_text: Mapped[str] = mapped_column(String(40), default="")
    standard_name: Mapped[str] = mapped_column(String(160))
    brand: Mapped[str | None] = mapped_column(String(80))
    is_store_brand: Mapped[bool] = mapped_column(Boolean, default=False)
    size_value: Mapped[Decimal | None] = mapped_column(Numeric(10, 3))
    size_unit: Mapped[str | None] = mapped_column(String(20))
    is_sold_by_weight: Mapped[bool] = mapped_column(Boolean, default=False)
    category_id: Mapped[int] = mapped_column(ForeignKey("product_category.id"))
    categorised_by: Mapped[str] = mapped_column(String(10), default="seed")  # seed | ai | user | none
    review_status: Mapped[str] = mapped_column(String(20), default="ok")  # ok | needs_review
    ai_confidence: Mapped[float | None] = mapped_column(Float)

    category: Mapped[ProductCategory] = relationship()
    __table_args__ = (UniqueConstraint("retailer_id", "receipt_name", "size_text"),)


class Invoice(Base):
    """One shop receipt (Coles prints 'Tax Invoice')."""

    __tablename__ = "invoice"
    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("member.id"))
    store_id: Mapped[int] = mapped_column(ForeignKey("store.id"))
    document_id: Mapped[int | None] = mapped_column(ForeignKey("document.id"))
    invoice_number: Mapped[str | None] = mapped_column(String(40))
    register_no: Mapped[str | None] = mapped_column(String(10))
    receipt_no: Mapped[str | None] = mapped_column(String(10))
    purchased_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True))
    purchase_date: Mapped[dt.date] = mapped_column(Date)
    channel: Mapped[str] = mapped_column(String(20), default="In-store")
    item_count: Mapped[int] = mapped_column(Integer)
    subtotal_amount: Mapped[Decimal] = mapped_column(Money)
    discount_amount: Mapped[Decimal] = mapped_column(Money, default=0)
    total_amount: Mapped[Decimal] = mapped_column(Money)
    gst_amount: Mapped[Decimal] = mapped_column(Money, default=0)
    total_savings: Mapped[Decimal | None] = mapped_column(Money)
    flybuys_redeemed: Mapped[Decimal] = mapped_column(Money, default=0)
    amount_paid: Mapped[Decimal] = mapped_column(Money)
    payment_method: Mapped[str | None] = mapped_column(String(20))
    source_file_name: Mapped[str | None] = mapped_column(String(255))
    # The bank transaction that paid for this receipt, once the statement covering it is loaded.
    bank_transaction_id: Mapped[int | None] = mapped_column(ForeignKey("bank_transaction.id"), unique=True)
    notes: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    store: Mapped[Store] = relationship()
    member: Mapped[Member] = relationship()
    bank_transaction: Mapped[BankTransaction | None] = relationship(back_populates="invoice")
    items: Mapped[list[InvoiceItem]] = relationship(back_populates="invoice", cascade="all, delete-orphan", order_by="InvoiceItem.line_no")
    discounts: Mapped[list[InvoiceDiscount]] = relationship(back_populates="invoice", cascade="all, delete-orphan", order_by="InvoiceDiscount.line_no")

    __table_args__ = (UniqueConstraint("store_id", "invoice_number"), Index("ix_invoice_date", "purchase_date"))


class InvoiceItem(Base):
    __tablename__ = "invoice_item"
    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoice.id", ondelete="CASCADE"))
    line_no: Mapped[int] = mapped_column(Integer)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"))
    receipt_text: Mapped[str] = mapped_column(String(200))
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    unit_price: Mapped[Decimal | None] = mapped_column(Money)
    weight_kg: Mapped[Decimal | None] = mapped_column(Numeric(10, 3))
    price_per_kg: Mapped[Decimal | None] = mapped_column(Money)
    gross_amount: Mapped[Decimal] = mapped_column(Money)
    discount_amount: Mapped[Decimal] = mapped_column(Money, default=0)
    discount_pct: Mapped[Decimal | None] = mapped_column(Numeric(5, 1))
    deal_text: Mapped[str | None] = mapped_column(String(300))
    net_amount: Mapped[Decimal] = mapped_column(Money)
    is_on_special: Mapped[bool] = mapped_column(Boolean, default=False)
    is_gst_applicable: Mapped[bool] = mapped_column(Boolean, default=False)
    gst_amount: Mapped[Decimal] = mapped_column(Money, default=0)

    invoice: Mapped[Invoice] = relationship(back_populates="items")
    product: Mapped[Product] = relationship()
    __table_args__ = (UniqueConstraint("invoice_id", "line_no"), Index("ix_item_product", "product_id"))


class InvoiceDiscount(Base):
    """One printed deal line and the item lines it was shared across."""

    __tablename__ = "invoice_discount"
    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoice.id", ondelete="CASCADE"))
    line_no: Mapped[int] = mapped_column(Integer)
    description: Mapped[str] = mapped_column(String(200))
    discount_type: Mapped[str] = mapped_column(String(20))  # MULTIBUY | OFFER
    deal_quantity: Mapped[int | None] = mapped_column(Integer)
    deal_price: Mapped[Decimal | None] = mapped_column(Money)
    amount: Mapped[Decimal] = mapped_column(Money)
    allocation: Mapped[str] = mapped_column(String(20))  # deal_match | line_above
    item_line_nos: Mapped[list] = mapped_column(JSON, default=list)  # line_no of the items it applies to

    invoice: Mapped[Invoice] = relationship(back_populates="discounts")


# ---------------------------------------------------------------- planning


class RecurringBill(Base):
    """A bill expected on a schedule: rent, phone, internet, insurance, water."""

    __tablename__ = "recurring_bill"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    kind: Mapped[str] = mapped_column(String(10), default="bill")  # rent | bill
    merchant_id: Mapped[int | None] = mapped_column(ForeignKey("merchant.id"))
    member_id: Mapped[int | None] = mapped_column(ForeignKey("member.id"))  # who pays it
    cadence: Mapped[str] = mapped_column(String(20))  # every_n_days | monthly | quarterly
    amount: Mapped[Decimal | None] = mapped_column(Money)  # empty = average of what the merchant charged
    every_days: Mapped[int | None] = mapped_column(Integer)
    anchor_date: Mapped[dt.date | None] = mapped_column(Date)  # a known payment / next due date
    day_of_month: Mapped[int | None] = mapped_column(Integer)
    note: Mapped[str | None] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    merchant: Mapped[Merchant | None] = relationship()
    member: Mapped[Member | None] = relationship()


class IncomeSource(Base):
    """Regular pay, used for projections."""

    __tablename__ = "income_source"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    member_id: Mapped[int | None] = mapped_column(ForeignKey("member.id"))
    merchant_id: Mapped[int | None] = mapped_column(ForeignKey("merchant.id"))
    amount: Mapped[Decimal] = mapped_column(Money)
    cadence: Mapped[str] = mapped_column(String(20), default="weekly")  # weekly | fortnightly | monthly
    weekday: Mapped[int | None] = mapped_column(Integer)  # 0 = Monday
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    member: Mapped[Member | None] = relationship()


class Setting(Base):
    __tablename__ = "setting"
    key: Mapped[str] = mapped_column(String(60), primary_key=True)
    value: Mapped[dict | list | str | int | float | None] = mapped_column(JSON)
