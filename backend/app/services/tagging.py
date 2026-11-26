"""Tagging: turn a bank description into merchant, category, subcategory, nature and frequency.

Rules come from the database (the seeded set, plus those saved by confirmations in the
Review screen). First match in priority order wins. Money in that no rule covers is a refund.
Money out that no rule covers is Uncategorised and goes to the AI categoriser.
"""
import datetime as dt
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..models import Category, Merchant, Rule


@dataclass
class Tag:
    merchant_id: int | None
    category_id: int
    flow: str
    subcategory: str | None
    nature: str
    frequency: str
    matched: bool  # False when it fell through to Refunds / Uncategorised
    rule_id: int | None = None


class Tagger:
    def __init__(self, db: Session):
        self.db = db
        self.reload()

    def reload(self) -> None:
        self.rules = list(
            self.db.execute(
                select(Rule).where(Rule.is_active).options(joinedload(Rule.merchant), joinedload(Rule.category)).order_by(Rule.priority, Rule.id)
            ).scalars()
        )
        cats = {c.key: c for c in self.db.execute(select(Category).where(Category.key.is_not(None))).scalars()}
        self.refunds, self.uncategorised = cats["refunds"], cats["uncategorised"]

    def tag(self, description: str, amount: Decimal, date: dt.date) -> Tag:
        d = description.upper()
        credit = amount > 0
        fallback_merchant: Merchant | None = None
        for r in self.rules:
            if r.keyword not in d:
                continue
            if fallback_merchant is None:
                fallback_merchant = r.merchant  # first keyword hit names the merchant, whatever the direction
            if r.keyword2 and r.keyword2 not in d:
                continue
            if r.direction == "credit" and not credit or r.direction == "debit" and credit:
                continue
            if r.date_to and date > r.date_to:
                continue
            return Tag(merchant_id=r.merchant_id, category_id=r.category_id, flow=r.category.kind,
                       subcategory=r.subcategory or r.merchant.name, nature=r.nature, frequency=r.frequency, matched=True, rule_id=r.id)
        m = fallback_merchant
        if credit:  # any other money in is a refund
            return Tag(merchant_id=m.id if m else None, category_id=self.refunds.id, flow="income",
                       subcategory=m.name if m else "Other", nature="variable", frequency="Ad hoc", matched=False)
        return Tag(merchant_id=m.id if m else None, category_id=self.uncategorised.id, flow="expense",
                   subcategory=m.name if m else "Unknown", nature="variable", frequency="Ad hoc", matched=False)


def get_or_create_merchant(db: Session, name: str, category_id: int | None = None) -> Merchant:
    name = name.strip()[:160]
    m = db.execute(select(Merchant).where(Merchant.name.ilike(name))).scalar_one_or_none()
    if not m:
        m = Merchant(name=name, category_id=category_id)
        db.add(m)
        db.flush()
    return m


def add_user_rule(db: Session, keyword: str, merchant: Merchant, category: Category, subcategory: str | None,
                  nature: str, frequency: str, direction: str, source: str = "user") -> Rule:
    """Save a rule from a confirmation in Review. It goes ahead of the seeded rules so the user's choice wins."""
    keyword = keyword.strip().upper()[:160]
    existing = db.execute(
        select(Rule).where(Rule.keyword == keyword, Rule.direction == direction, Rule.date_to.is_(None), Rule.keyword2.is_(None))
    ).scalars().first()
    if existing:
        existing.merchant_id, existing.category_id = merchant.id, category.id
        existing.subcategory, existing.nature, existing.frequency, existing.is_active = subcategory, nature, frequency, True
        if existing.source == "ai":
            existing.source = source
        return existing
    lowest = db.execute(select(Rule.priority).order_by(Rule.priority).limit(1)).scalar() or 10
    rule = Rule(priority=lowest - 1, keyword=keyword, direction=direction, merchant_id=merchant.id, category_id=category.id,
                subcategory=subcategory, nature=nature, frequency=frequency, source=source)
    db.add(rule)
    if merchant.category_id is None and category.kind == "expense":
        merchant.category_id = category.id
    return rule
