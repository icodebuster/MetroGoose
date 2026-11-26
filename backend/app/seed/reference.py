"""Starting data.

Two parts:
  - what every household gets: the built-in categories, rules for national chains, and the Coles
    product catalogue. It is all in this file and catalog.json.
  - what one household brings: its people, accounts, own categories, rules, bills, income and
    settings. That comes from a household file (see household.example.json), which is optional.
    Without one the app starts empty and is set up in Settings.

Everything is editable in the app afterwards. seed() only adds what is missing, so it is safe to
run again, and it never changes a row that already exists.
"""
import datetime as dt
import json
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import (
    BankAccount,
    Category,
    IncomeSource,
    Member,
    Merchant,
    Product,
    ProductCategory,
    RecurringBill,
    Retailer,
    Rule,
    Setting,
    Store,
    User,
)
from ..parsers.coles import size_parts
from ..security import hash_password

# Built-in categories: key, name, kind, default nature, tone, description.
# The code finds these by key, so a household may rename any of them.
CATEGORIES = [
    ("salary", "Salary", "income", "recurring", "green", "Pay from an employer"),
    ("refunds", "Refunds", "income", "variable", "gray", "Money back from a shop"),
    ("other_income", "Other income", "income", "variable", "blue", "Any other money earned"),
    ("savings_in", "Savings brought in", "savings_in", "savings", "violet", "Your own savings moved in from elsewhere. Never counted as income"),
    ("savings_out", "Savings sent out", "savings_out", "savings", "violet", "Savings moved back out"),
    ("transfer", "Internal transfer", "transfer", "transfer", "gray", "Between the household's own accounts. Left out of totals"),
    ("rent", "Rent", "expense", "fixed", "blue", "Rent or mortgage payments"),
    ("groceries", "Groceries", "expense", "variable", "brand", "Supermarkets and food shops"),
    ("bills", "Bills & utilities", "expense", "fixed", "amber", "Phone, internet, electricity, water, insurance, subscriptions"),
    ("shopping", "Shopping", "expense", "variable", "violet", "Department stores, online marketplaces, hardware and other general shopping"),
    ("petrol", "Petrol", "expense", "variable", "orange", "Fuel"),
    ("transport", "Transport", "expense", "variable", "blue", "Tolls, parking, registration, public transport"),
    ("dining", "Dining & takeaway", "expense", "variable", "orange", "Restaurants and takeaway"),
    ("health", "Health", "expense", "variable", "red", "Chemist and medical"),
    ("personal_care", "Personal care", "expense", "variable", "violet", "Haircuts and grooming"),
    ("school", "School & kids", "expense", "variable", "amber", "School fees, books, activities"),
    ("donations", "Donations", "expense", "variable", "green", "Charity"),
    ("uncategorised", "Uncategorised", "expense", "variable", "red", "Not recognised yet. Fix these in Review"),
]
LAST = "uncategorised"  # always sorted after every other category

# Starter rules for national chains, in the order they are tried: keyword, direction, merchant,
# category key, subcategory (None means "use the merchant name"), nature, frequency.
D, C = "debit", "credit"
STARTER_RULES = [
    ("COLES", D, "Coles", "groceries", None, "variable", "Weekly"),
    ("ALDI", D, "Aldi", "groceries", None, "variable", "Weekly"),
    ("WOOLWORTHS", D, "Woolworths", "groceries", None, "variable", "Weekly"),
    ("IGA ", D, "IGA", "groceries", None, "variable", "Weekly"),
    ("BAKERS DELIGHT", D, "Bakers Delight", "groceries", None, "variable", "Weekly"),
    ("AMAZON", D, "Amazon", "shopping", None, "variable", "Ad hoc"),
    ("TEMU", D, "Temu", "shopping", None, "variable", "Ad hoc"),
    ("KMART", D, "Kmart", "shopping", None, "variable", "Ad hoc"),
    ("OFFICEWORKS", D, "Officeworks", "shopping", None, "variable", "Ad hoc"),
    ("BUNNINGS", D, "Bunnings", "shopping", None, "variable", "Ad hoc"),
    ("BIG W", D, "Big W", "shopping", None, "variable", "Ad hoc"),
    ("TARGET", D, "Target", "shopping", None, "variable", "Ad hoc"),
    ("IKEA", D, "IKEA", "shopping", None, "variable", "Ad hoc"),
    ("EBAY", D, "eBay", "shopping", None, "variable", "Ad hoc"),
    ("AMPOL", D, "Ampol", "petrol", None, "variable", "Weekly"),
    ("CALTEX", D, "Caltex", "petrol", None, "variable", "Weekly"),
    ("SHELL", D, "Shell", "petrol", None, "variable", "Weekly"),
    ("7-ELEVEN", D, "7-Eleven", "petrol", None, "variable", "Weekly"),
    ("BP ", D, "BP", "petrol", None, "variable", "Weekly"),
    ("UNITED PETROL", D, "United", "petrol", None, "variable", "Weekly"),
    ("LINKT", D, "Linkt", "transport", "Tolls - Linkt", "variable", "Ad hoc"),
    ("UBER EATS", D, "Uber Eats", "dining", None, "variable", "Ad hoc"),
    ("MENULOG", D, "Menulog", "dining", None, "variable", "Ad hoc"),
    ("DOORDASH", D, "DoorDash", "dining", None, "variable", "Ad hoc"),
    ("KFC", D, "KFC", "dining", None, "variable", "Ad hoc"),
    ("MCDONALDS", D, "McDonald's", "dining", None, "variable", "Ad hoc"),
    ("HUNGRY JACKS", D, "Hungry Jack's", "dining", None, "variable", "Ad hoc"),
    ("CHEMIST WAREHOUSE", D, "Chemist Warehouse", "health", None, "variable", "Ad hoc"),
    ("PRICELINE", D, "Priceline Pharmacy", "health", None, "variable", "Ad hoc"),
    ("TELSTRA", D, "Telstra", "bills", "Phone - Telstra", "fixed", "Monthly"),
    ("OPTUS", D, "Optus", "bills", "Phone - Optus", "fixed", "Monthly"),
    ("VODAFONE", D, "Vodafone", "bills", "Phone - Vodafone", "fixed", "Monthly"),
    ("LEBARA", D, "Lebara", "bills", "Phone - Lebara", "fixed", "Monthly"),
    ("ALINTA", D, "Alinta Energy", "bills", "Electricity - Alinta", "fixed", "Monthly"),
    ("NETFLIX", D, "Netflix", "bills", "Netflix subscription", "fixed", "Monthly"),
    ("SPOTIFY", D, "Spotify", "bills", "Spotify subscription", "fixed", "Monthly"),
    ("OPENAI", D, "ChatGPT (OpenAI)", "bills", "ChatGPT subscription", "fixed", "Monthly"),
    ("SCHOLASTIC", D, "Scholastic", "school", None, "variable", "Termly"),
    ("PAYPAL AUSTRALIA", C, "PayPal", "refunds", None, "variable", "Ad hoc"),  # the cents PayPal sends to verify an account
]

SETTINGS = {"projection_months": 3}


def load_household() -> dict:
    """The household file, or {} when there is none."""
    path = get_settings().household_path
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def _get(db: Session, model, **where):
    return db.execute(select(model).filter_by(**where)).scalar_one_or_none()


def _date(value) -> dt.date | None:
    return dt.date.fromisoformat(value) if value else None


def seed(db: Session, household: dict | None = None) -> dict:
    """Add any missing starting rows. Returns counts of what was added."""
    hh = load_household() if household is None else household
    added: dict[str, int] = {}

    def bump(k):
        added[k] = added.get(k, 0) + 1

    # ---- people and accounts
    members = {m.display_name: m for m in db.execute(select(Member)).scalars()}

    def member(name: str | None, full_name: str | None = None) -> Member | None:
        if not name:
            return None
        if name not in members:
            members[name] = Member(display_name=name, full_name=full_name)
            db.add(members[name])
            db.flush()
            bump("members")
        return members[name]

    for m in hh.get("members", []):
        member(m["display_name"], m.get("full_name"))
    for a in hh.get("accounts", []):
        if not _get(db, BankAccount, number_last4=a["number_last4"]):
            db.add(BankAccount(member_id=member(a["member"]).id, bank=a.get("bank") or "CommBank", account_type=a.get("account_type"),
                               number_last4=a["number_last4"]))
            bump("accounts")

    # ---- categories: the built-in ones by key, then the household's own by name
    by_key: dict[str, Category] = {c.key: c for c in db.execute(select(Category).where(Category.key.is_not(None))).scalars()}
    renamed = hh.get("builtin_categories", {})
    for i, (key, name, kind, nature, tone, desc) in enumerate(CATEGORIES):
        if key not in by_key:
            own = renamed.get(key, {})  # a household may give a built-in category its own name, colour and description
            c = Category(key=key, name=own.get("name") or name, kind=kind, default_nature=nature, tone=own.get("tone") or tone,
                         sort_order=10_000 if key == LAST else (i + 1) * 10, is_system=True, description=own.get("description") or desc)
            db.add(c)
            by_key[key] = c
            bump("categories")
    db.flush()
    by_name: dict[str, Category] = {c.name: c for c in db.execute(select(Category)).scalars()}
    for c in hh.get("categories", []):
        if c["name"] not in by_name:
            top = max((x.sort_order for x in by_name.values() if x.key != LAST), default=0)
            by_name[c["name"]] = Category(name=c["name"], kind=c.get("kind") or "expense", default_nature=c.get("default_nature") or "variable",
                                          tone=c.get("tone"), sort_order=top + 10, is_system=False, description=c.get("description"))
            db.add(by_name[c["name"]])
            bump("categories")
    db.flush()

    def category(ref: str) -> Category:
        """A category named in a household file, by key or by name."""
        found = by_key.get(ref) or by_name.get(ref)
        if not found:
            raise ValueError(f"The household file names a category that does not exist: {ref!r}")
        return found

    merchants: dict[str, Merchant] = {m.name: m for m in db.execute(select(Merchant)).scalars()}

    def merchant(name: str, usual: Category | None = None) -> Merchant:
        if name not in merchants:
            merchants[name] = Merchant(name=name, category_id=usual.id if usual else None)
            db.add(merchants[name])
            db.flush()
            bump("merchants")
        return merchants[name]

    # ---- rules: the household's own first, so they win, then the starter rules it does not already cover
    if not db.execute(select(Rule.id).limit(1)).first():
        rules = [(r["keyword"].upper(), (r.get("keyword2") or "").upper() or None, r.get("direction") or "debit", _date(r.get("date_to")), r["merchant"],
                  category(r["category"]), r.get("subcategory"), r.get("nature") or "variable", r.get("frequency") or "Ad hoc") for r in hh.get("rules", [])]
        covered = {(kw, direction) for kw, kw2, direction, date_to, *_ in rules if kw2 is None and date_to is None}
        rules += [(kw, None, direction, None, mname, by_key[cat], sub, nature, freq) for kw, direction, mname, cat, sub, nature, freq in STARTER_RULES
                  if (kw, direction) not in covered]
        for i, (kw, kw2, direction, date_to, mname, cat, sub, nature, freq) in enumerate(rules):
            # the usual category for a merchant is its open-ended rule, not a dated one
            m = merchant(mname, cat if (date_to is None and direction != C) else None)
            if m.category_id is None and date_to is None and cat.kind == "expense":
                m.category_id = cat.id
            db.add(Rule(priority=(i + 1) * 10, keyword=kw, keyword2=kw2, direction=direction, date_to=date_to, merchant_id=m.id,
                        category_id=cat.id, subcategory=sub, nature=nature, frequency=freq, source="seed"))
            bump("rules")

    # ---- the household's bills, regular income and settings
    for b in hh.get("bills", []):
        if not _get(db, RecurringBill, name=b["name"]):
            payer = member(b.get("member"))
            db.add(RecurringBill(name=b["name"], kind=b.get("kind") or "bill", merchant_id=merchant(b["merchant"]).id if b.get("merchant") else None,
                                 member_id=payer.id if payer else None, cadence=b["cadence"], amount=Decimal(str(b["amount"])) if b.get("amount") is not None else None,
                                 every_days=b.get("every_days"), anchor_date=_date(b.get("anchor_date")), day_of_month=b.get("day_of_month"), note=b.get("note")))
            bump("bills")
    for i in hh.get("income", []):
        if not _get(db, IncomeSource, name=i["name"]):
            paid_to = member(i.get("member"))
            db.add(IncomeSource(name=i["name"], member_id=paid_to.id if paid_to else None, merchant_id=merchant(i["merchant"]).id if i.get("merchant") else None,
                                amount=Decimal(str(i["amount"])), cadence=i.get("cadence") or "weekly", weekday=i.get("weekday")))
            bump("income_sources")
    for k, v in {**SETTINGS, **hh.get("settings", {})}.items():
        if v is not None and not db.get(Setting, k):
            db.add(Setting(key=k, value=v))
            bump("settings")

    _seed_catalog(db, merchant, hh.get("stores", []), bump)
    _seed_users(db, member, bump)
    db.commit()
    return added


def _seed_catalog(db: Session, merchant, stores: list[dict], bump) -> None:
    data = json.loads((Path(__file__).parent / "catalog.json").read_text(encoding="utf-8"))
    retailers = {}
    for r in data["retailers"]:
        row = _get(db, Retailer, retailer_name=r["retailer_name"])
        if not row:
            row = Retailer(retailer_name=r["retailer_name"], legal_name=r["legal_name"], abn=r["abn"], website=r["website"],
                           merchant_id=merchant(r["merchant"]).id)
            db.add(row)
            bump("retailers")
        retailers[r["retailer_name"]] = row
    db.flush()
    for s in stores:  # a household may name the shops it uses; any other store is added when its first receipt is imported
        rid = retailers[s.get("retailer") or "Coles"].id
        if not _get(db, Store, retailer_id=rid, store_number=s["store_number"]):
            db.add(Store(retailer_id=rid, **{k: v for k, v in s.items() if k != "retailer"}))
            bump("stores")
    pcats = {}
    for c in data["product_categories"]:
        row = _get(db, ProductCategory, key=c["key"])
        if not row:
            row = ProductCategory(**c)
            db.add(row)
            bump("product_categories")
        pcats[c["key"]] = row
    db.flush()
    coles = retailers["Coles"]
    have = {(p.receipt_name, p.size_text) for p in db.execute(select(Product).filter_by(retailer_id=coles.id)).scalars()}
    for p in data["products"]:
        if (p["receipt_name"], p["size_text"]) in have:
            continue
        val, unit, by_weight = size_parts(p["size_text"] or None)
        db.add(Product(retailer_id=coles.id, receipt_name=p["receipt_name"], size_text=p["size_text"], standard_name=p["standard_name"],
                       brand=p["brand"], is_store_brand=p["brand"] == "Coles", size_value=val, size_unit=unit, is_sold_by_weight=by_weight,
                       category_id=pcats[p["category"]].id, categorised_by="seed"))
        bump("products")


def _seed_users(db: Session, member, bump) -> None:
    """The first sign-ins, from SEED_USERS. A member named there is created if the household does not have one yet."""
    s = get_settings()
    if not s.seed_users.strip() or not s.seed_password.strip():
        return
    for spec in s.seed_users.split(","):
        parts = [p.strip() for p in spec.split(":")]
        if len(parts) < 2 or not parts[0]:
            continue
        email, name = parts[0].lower(), parts[1]
        if not _get(db, User, email=email):
            linked = member(parts[2]) if len(parts) > 2 and parts[2] else None
            db.add(User(email=email, display_name=name, password_hash=hash_password(s.seed_password), member_id=linked.id if linked else None))
            bump("users")
