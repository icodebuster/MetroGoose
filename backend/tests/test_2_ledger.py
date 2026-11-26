"""The import pipeline and the figures built on it, on the made-up September data."""
import datetime as dt
from decimal import Decimal

from sqlalchemy import select

from app.models import BankTransaction, Invoice, Product
from app.services import ledger, matching


def by_desc(db, text):
    return db.execute(select(BankTransaction).where(BankTransaction.description.ilike(f"%{text}%"))).scalars().first()


def test_import_counts(loaded):
    assert loaded["alex"].rows_new == 9 and loaded["sam"].rows_new == 3
    assert loaded["alex"].uncategorised == 1  # the mystery trader
    assert loaded["receipt"].new_products == 1  # dragonfruit gelato is not in the catalogue


def test_household_rules_and_starter_rules_tag_together(db):
    cat = lambda text: by_desc(db, text).category.name  # noqa: E731
    assert cat("Salary Acme") == "Salary"
    assert cat("From MORGAN LEE") == "Savings from overseas"   # the household's own name for the built-in savings category
    assert cat("To Morgan Lee") == "Savings sent out"
    assert cat("555000") == "Rent"
    assert cat("LEBARA") == "Bills & utilities"                 # a starter rule
    assert cat("S Taylor") == "Internal transfer" and cat("from Alex Taylor") == "Internal transfer"
    assert cat("COLES 1234") == "Groceries"                     # a starter rule
    assert cat("AMAZON") == "Shopping"  # the household's "Moving in" rule ended on 31 Aug, so the starter rule applies
    unknown = by_desc(db, "ZZTOP")
    assert unknown.category.name == "Uncategorised" and unknown.review_status == "needs_review"


def test_receipt_links_to_its_bank_row(db, loaded):
    assert loaded["linked"] == 1
    inv = db.execute(select(Invoice)).scalar_one()
    assert inv.bank_transaction.description.startswith("COLES 1234") and inv.bank_transaction.amount == -inv.amount_paid
    assert matching.match_status(inv, matching.member_coverage(db)) == "linked"
    assert matching.link_receipts(db) == 0  # nothing is ever linked twice


def test_unknown_product_waits_for_review(db):
    p = db.execute(select(Product).where(Product.receipt_name == "DRAGONFRUIT GELATO")).scalar_one()
    assert p.review_status == "needs_review" and p.category.key == "other"


def test_totals_keep_savings_and_transfers_out_of_income(db):
    ctx = ledger.context(db)
    t = ledger.totals(ledger.load_entries(db, ctx))
    assert t["income"] == 3000.0                       # two pays; savings and the internal transfer are not income
    assert t["savings_in"] == 5000.0 and t["savings_out"] == 500.0
    assert t["expenses"] == round(900 + 481.86 + 30 + 64.20 + 23.50 + 27.90, 2)
    assert t["provisional"] == 0.0                      # the receipt is linked, so it is not counted twice
    assert t["net"] == round(5023.94 + 948.60, 2)       # equals the two closing balances


def test_money_flow_balances(db):
    flow = ledger.money_flow(ledger.load_entries(db, ledger.context(db)))
    into_hub = sum(l["value"] for l in flow["links"] if l["target"] == "hub")
    out_of_hub = sum(l["value"] for l in flow["links"] if l["source"] == "hub")
    assert round(into_hub, 2) == round(out_of_hub, 2)
    assert any(n["label"] == "Kept in accounts" for n in flow["nodes"])


def test_unlinked_receipt_after_coverage_is_provisional(db):
    inv = db.execute(select(Invoice)).scalar_one()
    cover = matching.member_coverage(db)
    saved = inv.bank_transaction_id
    try:
        inv.bank_transaction_id, inv.purchase_date = None, dt.date(2026, 10, 3)   # after the statement ends
        assert matching.match_status(inv, cover) == "awaiting_statement"
        db.flush()
        entries = ledger.load_entries(db, ledger.context(db))
        prov = [e for e in entries if e.provisional]
        assert len(prov) == 1 and prov[0].category_key == "groceries" and prov[0].amount == Decimal("-23.50")
        inv.purchase_date = dt.date(2026, 9, 2)                                   # well inside coverage, and no bank row
        assert matching.match_status(inv, cover) == "no_bank_match"
    finally:
        db.rollback()
        assert db.get(Invoice, inv.id).bank_transaction_id == saved
