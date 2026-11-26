"""Import a PDF: work out what it is, read it, check it, tag it and save it.

One entry point, import_pdf(), used by the upload endpoint and by the command line. A file is
either saved whole or not at all: a statement whose balances do not reconcile, or a receipt that
does not add up, is rejected with the reason and nothing is written.
"""
from __future__ import annotations

import hashlib
from collections import Counter
from dataclasses import asdict, dataclass, field
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import (
    BankAccount,
    BankTransaction,
    Category,
    Document,
    Invoice,
    InvoiceDiscount,
    InvoiceItem,
    Member,
    Product,
    ProductCategory,
    Retailer,
    Setting,
    Store,
)
from ..parsers import coles, commbank, pdf_text
from . import ai, matching, storage
from .tagging import Tagger, get_or_create_merchant

@dataclass
class ImportResult:
    file_name: str
    status: str = "imported"  # imported | duplicate | rejected | preview
    kind: str = "unknown"
    message: str = ""
    document_id: int | None = None
    account: str | None = None
    period_from: str | None = None
    period_to: str | None = None
    rows_total: int = 0
    rows_new: int = 0
    rows_duplicate: int = 0
    uncategorised: int = 0
    ai_suggested: int = 0
    new_products: int = 0
    receipts_linked: int = 0
    opening_balance: float | None = None
    closing_balance: float | None = None
    total_amount: float | None = None
    warnings: list[str] = field(default_factory=list)
    preview_rows: list[dict] = field(default_factory=list)

    def dict(self) -> dict:
        return asdict(self)


def import_pdf(db: Session, data: bytes, file_name: str, user_id: int | None = None, dry_run: bool = False, use_ai: bool = True) -> ImportResult:
    res = ImportResult(file_name=file_name)
    sha = hashlib.sha256(data).hexdigest()
    existing = db.execute(select(Document).where(Document.file_sha256 == sha)).scalar_one_or_none()
    if existing and existing.status == "imported":
        res.status, res.kind, res.document_id = "duplicate", existing.kind, existing.id
        when = existing.created_at.astimezone(ZoneInfo(get_settings().timezone))
        res.message = f"This exact file was already imported on {when:%-d %b %Y}."
        return res

    try:
        text = pdf_text.extract_text(data)
    except Exception as e:  # a damaged or password-protected PDF
        return _reject(db, res, sha, data, None, f"Could not read this PDF ({e.__class__.__name__}).", user_id, dry_run, existing)
    res.kind = pdf_text.detect_kind(text)

    try:
        if res.kind == "bank_statement":
            doc, rows = _import_statement(db, res, text, use_ai and not dry_run)
        elif res.kind == "receipt":
            doc, rows = _import_receipt(db, res, text, use_ai and not dry_run)
        else:
            raise Rejected("This is not a CommBank transaction listing or a Coles receipt. Other formats are not supported yet.")
    except Rejected as e:
        db.rollback()
        return _reject(db, res, sha, data, text, str(e), user_id, dry_run, None)

    if dry_run:
        db.rollback()
        res.status = "preview"
        return res

    folder = "statements" if res.kind == "bank_statement" else "receipts/coles"
    if existing:  # a file rejected earlier that now imports: reuse its row
        db.delete(existing)
        db.flush()
    doc.file_name, doc.file_sha256, doc.size_bytes, doc.uploaded_by_id = file_name, sha, len(data), user_id
    doc.storage_key = storage.save(folder, file_name, data, sha)
    doc.raw_text, doc.status, doc.message = text, "imported", res.message
    db.add(doc)
    db.flush()
    res.document_id = doc.id
    for row in rows:  # the transactions or the invoice this file produced
        row.document_id = doc.id
    db.flush()
    res.receipts_linked = matching.link_receipts(db)
    db.commit()
    return res


class Rejected(Exception):
    pass


def _reject(db, res, sha, data, text, message, user_id, dry_run, existing) -> ImportResult:
    res.status, res.message = "rejected", message
    if not dry_run:
        doc = existing or db.execute(select(Document).where(Document.file_sha256 == sha)).scalar_one_or_none() or Document(file_sha256=sha)
        doc.kind, doc.file_name, doc.size_bytes, doc.status, doc.message = res.kind, res.file_name, len(data), "rejected", message
        doc.uploaded_by_id, doc.raw_text = user_id, text
        db.add(doc)
        db.commit()
        res.document_id = doc.id
    return res


# ------------------------------------------------------------------ bank statements


def _import_statement(db: Session, res: ImportResult, text: str, use_ai: bool) -> tuple[Document, list]:
    st = commbank.parse(text)
    if not st.rows:
        raise Rejected("No transactions found. Download the transaction listing PDF from NetBank or the CommBank app.")
    account = db.execute(select(BankAccount).where(BankAccount.number_last4 == st.last4)).scalar_one_or_none()
    if not account:
        raise Rejected(f"Unknown account ending {st.last4 or '????'}. Add it under Settings > Household, then upload again.")
    res.account = account.member.display_name
    res.period_from, res.period_to = str(st.period_from), str(st.period_to)
    res.rows_total = len(st.rows)
    res.opening_balance, res.closing_balance = float(st.opening_balance), float(st.closing_balance)

    breaks = commbank.balance_breaks(st.rows)
    if breaks:
        b = breaks[0]
        raise Rejected(f"The running balance does not reconcile at {len(breaks)} row(s), first on {b.date:%d %b %Y} ({b.description[:40]}). Nothing was imported.")

    # rows already in the ledger: same account, date and amount (statements may overlap)
    have = Counter(db.execute(select(BankTransaction.posted_on, BankTransaction.amount).where(BankTransaction.account_id == account.id)).all())
    new = []
    for r in st.rows:
        k = (r.date, r.amount)
        if have[k]:
            have[k] -= 1
            continue
        new.append(r)
    res.rows_new, res.rows_duplicate = len(new), len(st.rows) - len(new)

    last = db.execute(
        select(BankTransaction).where(BankTransaction.account_id == account.id).order_by(BankTransaction.posted_on.desc(), BankTransaction.seq.desc()).limit(1)
    ).scalar_one_or_none()
    if last and new:
        if new[0].date >= last.posted_on:
            expected = last.balance + sum((r.amount for r in new), Decimal("0"))
            if expected != st.closing_balance:
                raise Rejected(f"Ledger balance ${last.balance:,.2f} plus the new rows gives ${expected:,.2f}, but the statement closes at "
                               f"${st.closing_balance:,.2f}. A statement in between is probably missing. Nothing was imported.")
        else:
            res.warnings.append("Some new rows are dated before the latest row already loaded. Check for a gap in earlier statements.")

    tagger = Tagger(db)
    seq0 = (db.execute(select(func.max(BankTransaction.seq)).where(BankTransaction.account_id == account.id)).scalar() or 0) + 1
    txns: list[BankTransaction] = []
    for i, r in enumerate(new):
        t = tagger.tag(r.description, r.amount, r.date)
        is_unknown = t.category_id == tagger.uncategorised.id
        txns.append(BankTransaction(
            account_id=account.id, posted_on=r.date, value_date=r.value_date, seq=seq0 + i, description=r.description[:500],
            amount=r.amount, balance=r.balance, merchant_id=t.merchant_id, category_id=t.category_id, flow=t.flow,
            subcategory=t.subcategory, nature=t.nature, frequency=t.frequency,
            categorised_by="none" if is_unknown else "rule", review_status="needs_review" if is_unknown else "ok",
        ))
    db.add_all(txns)
    db.flush()

    unknown = [t for t in txns if t.categorised_by == "none"]
    if unknown and use_ai:
        outcome = categorise_transactions(db, unknown)
        res.ai_suggested = sum(1 for t in unknown if t.categorised_by == "ai")
        if outcome.error:
            res.warnings.append(outcome.error)
    res.uncategorised = sum(1 for t in txns if t.category_id == tagger.uncategorised.id)

    account.holder_name = account.holder_name or st.holder_name
    account.bsb = account.bsb or st.bsb
    account.account_type = st.account_type or account.account_type
    if st.period_to and (account.covered_to is None or st.period_to > account.covered_to):
        account.covered_to = st.period_to
    first = st.period_from or st.rows[0].date
    if account.covered_from is None or first < account.covered_from:
        account.covered_from = first

    cat_names = {c.id: c.name for c in db.execute(select(Category)).scalars()}
    res.preview_rows = [
        dict(date=str(t.posted_on), description=t.description, amount=float(t.amount), category=cat_names[t.category_id],
             subcategory=t.subcategory, categorised_by=t.categorised_by)
        for t in txns
    ]
    parts = [f"{res.rows_new} new transaction{'s' if res.rows_new != 1 else ''}"]
    if res.rows_duplicate:
        parts.append(f"{res.rows_duplicate} already loaded")
    if res.uncategorised:
        parts.append(f"{res.uncategorised} uncategorised")
    res.message = f"{res.account}, {st.period_from:%d %b %Y} to {st.period_to:%d %b %Y}: " + ", ".join(parts) + f". Closing balance ${st.closing_balance:,.2f}."
    return Document(kind="bank_statement", account_id=account.id, period_from=st.period_from, period_to=st.period_to,
                    rows_total=res.rows_total, rows_new=res.rows_new, rows_duplicate=res.rows_duplicate), txns


def categorise_transactions(db: Session, txns: list[BankTransaction]) -> ai.AiOutcome:
    """Ask the AI about transactions no rule covers and apply what it says, flagged for review."""
    cats = db.execute(select(Category).where(Category.kind.in_(("expense", "income"))).order_by(Category.sort_order)).scalars().all()
    by_name = {c.name: c for c in cats}
    unsure = next((c.name for c in cats if c.key == "uncategorised"), "Uncategorised")
    where = db.get(Setting, "location")
    items = [dict(id=t.id, description=t.description, direction="money in" if t.amount > 0 else "money out") for t in txns]
    outcome = ai.categorise_transactions(items, [dict(name=c.name, kind=c.kind, description=c.description) for c in cats],
                                         location=where.value if where else None, unsure=unsure)
    by_id = {t.id: t for t in txns}
    for r in outcome.results:
        t, cat = by_id.get(r.get("id")), by_name.get(r.get("category"))
        if not t or not cat:
            continue
        if (t.amount > 0) != (cat.kind == "income"):  # an expense category on money in, or the reverse: ignore it
            continue
        merchant = get_or_create_merchant(db, r["merchant"], cat.id if cat.kind == "expense" else None) if r.get("merchant") else None
        t.merchant_id = merchant.id if merchant else t.merchant_id
        t.category_id, t.flow = cat.id, cat.kind
        t.subcategory = (r.get("subcategory") or (merchant.name if merchant else None) or "")[:160] or None
        t.nature = r["nature"] if cat.kind == "expense" else "variable"
        t.frequency = r.get("frequency") or "Ad hoc"
        t.categorised_by, t.review_status = "ai", "needs_review"
        t.ai_confidence = max(0.0, min(1.0, float(r.get("confidence") or 0)))
        keyword = (r.get("keyword") or "").strip().upper()
        t.ai_reason = (r.get("reason") or "")[:500]
        # the keyword is offered in Review as the rule to save; only keep it if it really is in the description
        t.ai_keyword = keyword[:160] if keyword and keyword in t.description.upper() else None
    db.flush()
    return outcome


# ------------------------------------------------------------------ receipts


def _import_receipt(db: Session, res: ImportResult, text: str, use_ai: bool) -> tuple[Document, list]:
    try:
        rc = coles.parse(text, get_settings().timezone)
    except (ValueError, StopIteration) as e:
        raise Rejected(str(e) or "This receipt could not be read.") from None
    retailer = db.execute(select(Retailer).where(Retailer.retailer_name == "Coles")).scalar_one()
    store = db.execute(select(Store).where(Store.retailer_id == retailer.id, Store.store_number == rc.store_number)).scalar_one_or_none()
    if not store:
        name = rc.store_name_printed.removeprefix("CS ").title()
        store = Store(retailer_id=retailer.id, store_number=rc.store_number, store_name_printed=rc.store_name_printed,
                      store_name=f"Coles {name}", phone=rc.phone)
        db.add(store)
        db.flush()
    dup = db.execute(select(Invoice).where(Invoice.store_id == store.id, Invoice.invoice_number == rc.invoice_number)).scalar_one_or_none() \
        if rc.invoice_number else None
    if dup:
        raise Rejected(f"Receipt {rc.receipt_no} from {store.store_name} on {rc.purchase_date:%d %b %Y} is already loaded.")

    res.period_from = res.period_to = str(rc.purchase_date)
    res.rows_total = res.rows_new = len(rc.items)
    res.total_amount = float(rc.total_amount)

    # match each line to a product; unknown ones are created and sent to the AI
    pcats = {c.id: c for c in db.execute(select(ProductCategory)).scalars()}
    other = next(c for c in pcats.values() if c.key == "other")
    products: dict[tuple[str, str], Product] = {}
    created: list[Product] = []
    for it in rc.items:
        key = (it.desc, it.size or "")
        if key in products:
            continue
        p = db.execute(select(Product).where(Product.retailer_id == retailer.id, Product.receipt_name == it.desc, Product.size_text == key[1])).scalar_one_or_none()
        if not p:
            val, unit, by_weight = coles.size_parts(it.size)
            sibling = db.execute(select(Product).where(Product.retailer_id == retailer.id, Product.receipt_name == it.desc,
                                                       Product.review_status == "ok").limit(1)).scalar_one_or_none()
            p = Product(retailer_id=retailer.id, receipt_name=it.desc, size_text=key[1], size_value=val, size_unit=unit, is_sold_by_weight=by_weight)
            if sibling:  # same product in another pack size: reuse its name, brand and category
                p.standard_name, p.brand, p.is_store_brand, p.category_id = sibling.standard_name, sibling.brand, sibling.is_store_brand, sibling.category_id
                p.categorised_by, p.review_status = sibling.categorised_by, "ok"
            else:
                p.standard_name, p.category_id, p.categorised_by, p.review_status = it.desc.capitalize(), other.id, "none", "needs_review"
                created.append(p)
            db.add(p)
            db.flush()
        products[key] = p
    res.new_products = len(created)
    if created and use_ai:
        outcome = categorise_products(db, created)
        res.ai_suggested = sum(1 for p in created if p.categorised_by == "ai")
        if outcome.error:
            res.warnings.append(outcome.error)

    for it in rc.items:
        it.category_name = pcats[products[(it.desc, it.size or "")].category_id].category_name
    coles.share_discounts(rc)
    problems = coles.check(rc)
    if problems:
        raise Rejected("This receipt does not add up, so it was not saved. " + " ".join(problems))

    # whose receipts these are: the "receipts belong to" setting, or the first member until it is set
    owner = db.get(Setting, "receipt_member")
    member = (db.execute(select(Member).where(Member.display_name == owner.value)).scalar_one_or_none() if owner and owner.value else None) \
        or db.execute(select(Member).order_by(Member.id).limit(1)).scalar_one_or_none()
    if not member:
        raise Rejected("Add a household member under Settings > Household first, so the receipt has an owner.")
    inv = Invoice(
        member_id=member.id, store_id=store.id, invoice_number=rc.invoice_number, register_no=rc.register_no, receipt_no=rc.receipt_no,
        purchased_at=rc.purchased_at, purchase_date=rc.purchase_date, item_count=rc.item_count, subtotal_amount=rc.subtotal_amount,
        discount_amount=rc.discount_amount, total_amount=rc.total_amount, gst_amount=rc.gst_amount, total_savings=rc.total_savings,
        flybuys_redeemed=rc.flybuys_redeemed, amount_paid=rc.amount_paid, payment_method=rc.payment_method, source_file_name=res.file_name,
    )
    for it in rc.items:
        inv.items.append(InvoiceItem(
            line_no=it.line_no, product_id=products[(it.desc, it.size or "")].id, receipt_text=it.receipt_text, quantity=it.quantity,
            unit_price=it.unit_price, weight_kg=it.weight_kg, price_per_kg=it.price_per_kg, gross_amount=it.gross_amount,
            discount_amount=it.discount_amount, discount_pct=it.discount_pct, deal_text=it.deal_text, net_amount=it.net_amount,
            is_on_special=it.is_on_special, is_gst_applicable=it.is_gst_applicable, gst_amount=it.gst_amount,
        ))
    for d in rc.discounts:
        inv.discounts.append(InvoiceDiscount(line_no=d.line_no, description=d.description, discount_type=d.discount_type, deal_quantity=d.deal_quantity,
                                             deal_price=d.deal_price, amount=d.amount, allocation=d.allocation, item_line_nos=d.item_line_nos))
    db.add(inv)
    db.flush()
    res.message = (f"{store.store_name}, {rc.purchase_date:%d %b %Y}: {rc.item_count} items, ${rc.total_amount:,.2f}"
                   + (f", {res.new_products} new product{'s' if res.new_products != 1 else ''} to review" if res.new_products else "") + ".")
    res.preview_rows = [dict(description=i.receipt_text, quantity=i.quantity, amount=float(i.net_amount)) for i in rc.items]
    return Document(kind="receipt", retailer_id=retailer.id, period_from=rc.purchase_date, period_to=rc.purchase_date,
                    rows_total=len(rc.items), rows_new=len(rc.items)), [inv]


def categorise_products(db: Session, products: list[Product]) -> ai.AiOutcome:
    """Ask the AI for the everyday name, brand and category of products seen for the first time."""
    cats = db.execute(select(ProductCategory).order_by(ProductCategory.sort_order)).scalars().all()
    by_key = {c.key: c for c in cats}
    key_of = {c.id: c.key for c in cats}
    # a steady sample of the household's own catalogue shows the naming style (every 8th product, in name order)
    known = db.execute(select(Product).where(Product.categorised_by.in_(("seed", "user"))).order_by(Product.receipt_name, Product.id)).scalars().all()
    examples = [dict(receipt_name=p.receipt_name, standard_name=p.standard_name, brand=p.brand, category=key_of[p.category_id]) for p in known[::8]][:60]
    items = [dict(id=p.id, receipt_name=p.receipt_name, size=p.size_text or None) for p in products]
    outcome = ai.categorise_products(items, [dict(key=c.key, group_name=c.group_name, category_name=c.category_name, subcategory_name=c.subcategory_name) for c in cats], examples)
    by_id = {p.id: p for p in products}
    for r in outcome.results:
        p, cat = by_id.get(r.get("id")), by_key.get(r.get("category"))
        if not p or not cat:
            continue
        p.standard_name = (r.get("standard_name") or p.standard_name)[:160]
        p.brand = (r.get("brand") or None) and r["brand"][:80]
        p.is_store_brand = p.brand == "Coles"
        p.category_id, p.categorised_by, p.review_status = cat.id, "ai", "needs_review"
        p.ai_confidence = max(0.0, min(1.0, float(r.get("confidence") or 0)))
    db.flush()
    return outcome
