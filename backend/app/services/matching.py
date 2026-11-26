"""Bind shop receipts to the bank transactions that paid for them.

A receipt and a bank row are the same purchase when the shop matches, the amount paid matches to
the cent, and the bank posted it on the day or up to five days later. Linked receipts are never
counted twice: the bank row carries the money, the receipt carries the detail.
"""
import datetime as dt

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import BankAccount, BankTransaction, Invoice, Retailer, Store

MAX_LAG_DAYS = 5


def link_receipts(db: Session) -> int:
    """Link every unlinked receipt it can. Returns how many new links were made."""
    made = 0
    retailer_merchant = {r.id: r.merchant_id for r in db.execute(select(Retailer)).scalars()}
    store_retailer = {s.id: (s.retailer_id, s.store_number) for s in db.execute(select(Store)).scalars()}
    taken = {i for (i,) in db.execute(select(Invoice.bank_transaction_id).where(Invoice.bank_transaction_id.is_not(None)))}
    invoices = db.execute(
        select(Invoice).where(Invoice.bank_transaction_id.is_(None), Invoice.amount_paid > 0).order_by(Invoice.purchased_at)
    ).scalars().all()
    for inv in invoices:
        retailer_id, store_number = store_retailer[inv.store_id]
        merchant_id = retailer_merchant.get(retailer_id)
        if not merchant_id:
            continue
        candidates = db.execute(
            select(BankTransaction).where(
                BankTransaction.merchant_id == merchant_id,
                BankTransaction.amount == -inv.amount_paid,
                BankTransaction.posted_on >= inv.purchase_date,
                BankTransaction.posted_on <= inv.purchase_date + dt.timedelta(days=MAX_LAG_DAYS),
            )
        ).scalars().all()
        candidates = [t for t in candidates if t.id not in taken]
        if not candidates:
            continue

        def rank(t: BankTransaction):
            return (
                0 if t.value_date == inv.purchase_date else 1,       # the card date printed by the bank is the best evidence
                0 if store_number and store_number in t.description else 1,  # the bank prints "COLES 1234 SUBURB"
                (t.posted_on - inv.purchase_date).days,
                t.id,
            )

        best = min(candidates, key=rank)
        inv.bank_transaction_id = best.id
        taken.add(best.id)
        made += 1
    db.flush()
    return made


def member_coverage(db: Session) -> dict[int, dt.date | None]:
    """How far each member's loaded statements go (the latest of their accounts)."""
    cover: dict[int, dt.date | None] = {}
    for a in db.execute(select(BankAccount).where(BankAccount.is_active)).scalars():
        if a.covered_to and (cover.get(a.member_id) is None or a.covered_to > cover[a.member_id]):
            cover[a.member_id] = a.covered_to
        cover.setdefault(a.member_id, None)
    return cover


def match_status(inv: Invoice, cover: dict[int, dt.date | None]) -> str:
    """linked, awaiting_statement (the statement covering it is not loaded yet) or no_bank_match."""
    if inv.bank_transaction_id:
        return "linked"
    covered_to = cover.get(inv.member_id)
    # a purchase in the last few days of a statement may post after the statement ends
    if covered_to is None or inv.purchase_date + dt.timedelta(days=MAX_LAG_DAYS) > covered_to:
        return "awaiting_statement"
    return "no_bank_match"
