"""Shared pieces for the routers: date-range parameters and row shapes."""
import datetime as dt

from fastapi import Query

from ..models import BankTransaction
from ..services.ledger import Entry, f2


class Range:
    """?from=YYYY-MM-DD&to=YYYY-MM-DD&account_id=1, all optional."""

    def __init__(
        self,
        frm: dt.date | None = Query(None, alias="from", description="First day, inclusive"),
        to: dt.date | None = Query(None, description="Last day, inclusive"),
        account_id: int | None = Query(None, description="Limit to one bank account"),
    ):
        self.frm, self.to, self.account_id = frm, to, account_id


class CategoryNames(dict):
    """Category id -> name, with the built-in key of each alongside."""

    def __init__(self, categories):
        cats = list(categories)
        super().__init__({c.id: c.name for c in cats})
        self.keys_by_id = {c.id: c.key for c in cats}


def entry_row(e: Entry) -> dict:
    return dict(id=e.id, source=e.source, txn_id=e.txn_id, invoice_id=e.invoice_id, date=e.date, account=e.member, account_id=e.account_id,
                description=e.description, merchant=e.merchant, merchant_id=e.merchant_id, amount=f2(e.amount), flow=e.flow, category=e.category,
                category_id=e.category_id, subcategory=e.subcategory, nature=e.nature, frequency=e.frequency, provisional=e.provisional)


def txn_row(t: BankTransaction, category_names: dict[int, str]) -> dict:
    """category_names maps a category id to its name. Passing a CategoryNames also fills category_key."""
    items_total = sum((i.amount for i in t.items), 0)
    return dict(
        id=t.id, date=t.posted_on, value_date=t.value_date, account=t.account.member.display_name, account_id=t.account_id, description=t.description,
        merchant=t.merchant.name if t.merchant else None, merchant_id=t.merchant_id, amount=f2(t.amount), balance=f2(t.balance), flow=t.flow,
        category=category_names[t.category_id], category_id=t.category_id, category_key=getattr(category_names, "keys_by_id", {}).get(t.category_id),
        subcategory=t.subcategory, nature=t.nature, frequency=t.frequency,
        categorised_by=t.categorised_by, review_status=t.review_status, ai_confidence=t.ai_confidence, ai_reason=t.ai_reason, ai_keyword=t.ai_keyword,
        note=t.note, invoice_id=t.invoice.id if t.invoice else None, items_count=len(t.items), items_total=f2(items_total), document_id=t.document_id,
    )
