"""Money in and money out: overview, income, expenses, merchants and bank transactions."""
import datetime as dt
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from ..db import get_db
from ..models import BankAccount, BankTransaction, Category, Document, Invoice, InvoiceItem, Merchant, Product, ProductCategory, Retailer, TransactionItem
from ..security import current_user
from ..services import ai, ledger, matching
from ..services.ledger import f2
from ..services.tagging import add_user_rule, get_or_create_merchant
from .common import CategoryNames, Range, entry_row, txn_row

router = APIRouter(prefix="/api", tags=["money"], dependencies=[Depends(current_user)])

NATURES = ["fixed", "variable", "one_time", "recurring", "savings", "transfer"]
FREQUENCIES = ["Weekly", "Fortnightly", "Monthly", "Quarterly", "Termly", "Yearly", "Ad hoc", "One-off"]


def _entries(db: Session, r: Range):
    ctx = ledger.context(db)
    return ctx, ledger.in_range(ledger.load_entries(db, ctx), r.frm, r.to, r.account_id)


def _category_names(db: Session) -> CategoryNames:
    return CategoryNames(db.execute(select(Category)).scalars())


@router.get("/meta")
def meta(db: Session = Depends(get_db)):
    """Option lists and coverage used across the app. One call at start-up."""
    ctx = ledger.context(db)
    cats = db.execute(select(Category).order_by(Category.sort_order, Category.name)).scalars().all()
    return dict(
        app="MetroGoose",
        categories=[dict(id=c.id, key=c.key, name=c.name, kind=c.kind, default_nature=c.default_nature, tone=c.tone, sort_order=c.sort_order,
                         is_system=c.is_system, description=c.description) for c in cats],
        accounts=ledger.balances(db, ctx),
        merchants=[dict(id=m.id, name=m.name, category_id=m.category_id) for m in db.execute(select(Merchant).order_by(Merchant.name)).scalars()],
        coverage=dict(min_date=ctx.min_date, max_date=ctx.max_date, average_from=ctx.average_from),
        natures=NATURES, frequencies=FREQUENCIES, ai=ai.status(),
    )


@router.get("/overview")
def overview(r: Range = Depends(), db: Session = Depends(get_db)):
    ctx, entries = _entries(db, r)
    by_cat = ledger.expenses_by_category(entries)
    merch = ledger.merchants(entries)
    all_entries = ledger.load_entries(db, ctx)
    awaiting = [e for e in all_entries if e.provisional]
    needs_review = db.execute(select(func.count()).select_from(BankTransaction).where(BankTransaction.review_status == "needs_review")).scalar()
    product_review = db.execute(select(func.count()).select_from(Product).where(Product.review_status == "needs_review")).scalar()
    return dict(
        range=dict(frm=r.frm or ctx.min_date, to=r.to or ctx.max_date),
        totals=ledger.totals(entries),
        flow=ledger.money_flow(entries),
        monthly=ledger.monthly(entries),
        categories=[{k: c[k] for k in ("category_id", "category", "total", "count", "share", "one_time", "provisional")} for c in by_cat["categories"]],
        merchants=[{k: m[k] for k in ("merchant_id", "merchant", "total", "visits", "categories")} for m in merch["merchants"][:10]],
        accounts=ledger.balances(db, ctx),
        alerts=dict(
            needs_review=needs_review, products_to_review=product_review,
            awaiting_statement=dict(count=len(awaiting), amount=f2(sum(e.out for e in awaiting))),
            missed_bills=ledger.bills(db, ctx, all_entries)["missed"],
            ai=ai.status(),
        ),
    )


@router.get("/income")
def income(r: Range = Depends(), db: Session = Depends(get_db)):
    ctx, entries = _entries(db, r)
    rows = [e for e in entries if e.flow in ("income", "savings_in")]
    return dict(totals=ledger.totals(entries), monthly=ledger.monthly(entries), **ledger.income_breakdown(entries), rows=[entry_row(e) for e in reversed(rows)])


@router.get("/expenses")
def expenses(r: Range = Depends(), db: Session = Depends(get_db)):
    ctx, entries = _entries(db, r)
    return dict(totals=ledger.totals(entries), monthly=ledger.monthly(entries), **ledger.expenses_by_category(entries))


@router.get("/expenses/categories/{category_id}")
def expense_category(category_id: int, r: Range = Depends(), db: Session = Depends(get_db)):
    cat = db.get(Category, category_id)
    if not cat:
        raise HTTPException(404, "That category does not exist.")
    ctx, entries = _entries(db, r)
    mine = [e for e in entries if e.category_id == category_id and e.flow == "expense"]
    data = ledger.expenses_by_category(mine)
    detail = data["categories"][0] if data["categories"] else dict(category_id=cat.id, category=cat.name, total=0.0, count=0, one_time=0.0, provisional=0.0,
                                                                   months={}, subs=[], merchants=[], share=0.0)
    all_total = ledger.totals(entries)["expenses"]
    detail["share"] = round(detail["total"] / all_total * 100, 1) if all_total else 0.0
    return dict(category=dict(id=cat.id, name=cat.name, kind=cat.kind, description=cat.description, tone=cat.tone), months=ledger.months_between(entries),
                summary=detail, rows=[entry_row(e) for e in reversed(mine)])


@router.get("/merchants")
def merchant_list(r: Range = Depends(), db: Session = Depends(get_db)):
    ctx, entries = _entries(db, r)
    return ledger.merchants(entries)


@router.get("/merchants/{merchant_id}")
def merchant_detail(merchant_id: int, r: Range = Depends(), db: Session = Depends(get_db)):
    """Everything spent at one merchant. For a shop with receipts, also what was bought."""
    m = db.get(Merchant, merchant_id)
    if not m:
        raise HTTPException(404, "That merchant does not exist.")
    ctx, entries = _entries(db, r)
    mine = [e for e in entries if e.merchant_id == merchant_id]
    spend = [e for e in mine if e.flow == "expense"]
    data = ledger.merchants(spend)
    summary = data["merchants"][0] if data["merchants"] else dict(merchant=m.name, merchant_id=m.id, categories=[], visits=0, items=0, total=0.0,
                                                                  avg_per_visit=0.0, months={}, first=None, last=None)
    by_cat = [{k: c[k] for k in ("category_id", "category", "total", "count")} for c in ledger.expenses_by_category(spend)["categories"]]
    by_sub: dict[str, dict] = {}
    for e in spend:
        s = by_sub.setdefault(f"{e.category}|{e.subcategory}", dict(category=e.category, subcategory=e.subcategory, total=0.0, count=0))
        s["total"] = round(s["total"] + float(e.out), 2)
        s["count"] += 1

    receipts = None
    retailer = db.execute(select(Retailer).where(Retailer.merchant_id == merchant_id)).scalar_one_or_none()
    if retailer:
        q = select(Invoice).join(Invoice.store).where(Invoice.store.has(retailer_id=retailer.id)).options(joinedload(Invoice.store)).order_by(Invoice.purchased_at.desc())
        if r.frm:
            q = q.where(Invoice.purchase_date >= r.frm)
        if r.to:
            q = q.where(Invoice.purchase_date <= r.to)
        invoices = db.execute(q).scalars().all()
        cover = matching.member_coverage(db)
        ids = [i.id for i in invoices]
        groups = db.execute(
            select(ProductCategory.group_name, ProductCategory.category_name, func.sum(InvoiceItem.net_amount), func.count())
            .join(Product, Product.category_id == ProductCategory.id).join(InvoiceItem, InvoiceItem.product_id == Product.id)
            .where(InvoiceItem.invoice_id.in_(ids)).group_by(ProductCategory.group_name, ProductCategory.category_name)
        ).all() if ids else []
        receipts = dict(
            retailer=retailer.retailer_name, count=len(invoices), total=f2(sum((i.total_amount for i in invoices), Decimal("0"))),
            paid=f2(sum((i.amount_paid for i in invoices), Decimal("0"))),
            groups=sorted((dict(group=g, category=c, total=f2(t), lines=n) for g, c, t, n in groups), key=lambda x: -x["total"]),
            invoices=[dict(id=i.id, purchased_at=i.purchased_at, purchase_date=i.purchase_date, store=i.store.store_name, item_count=i.item_count,
                           total_amount=f2(i.total_amount), amount_paid=f2(i.amount_paid), bank_transaction_id=i.bank_transaction_id,
                           match_status=matching.match_status(i, cover)) for i in invoices],
        )
    return dict(merchant=dict(id=m.id, name=m.name, category_id=m.category_id), months=ledger.months_between(entries), summary=summary,
                categories=by_cat, subcategories=sorted(by_sub.values(), key=lambda s: -s["total"]), receipts=receipts,
                rows=[entry_row(e) for e in reversed(mine)])


# ------------------------------------------------------------------ bank transactions


def _txn_query():
    return select(BankTransaction).options(
        joinedload(BankTransaction.merchant), joinedload(BankTransaction.account).joinedload(BankAccount.member),
        selectinload(BankTransaction.items), joinedload(BankTransaction.invoice),
    )


@router.get("/transactions")
def transactions(
    r: Range = Depends(), db: Session = Depends(get_db),
    category_id: int | None = None, merchant_id: int | None = None, flow: str | None = None,
    review: str | None = Query(None, description="needs_review or ok"), q: str | None = None,
):
    """Every bank row in the range. The table in the app searches, sorts and pages on the client."""
    query = _txn_query().order_by(BankTransaction.posted_on.desc(), BankTransaction.account_id, BankTransaction.seq.desc())
    if r.frm:
        query = query.where(BankTransaction.posted_on >= r.frm)
    if r.to:
        query = query.where(BankTransaction.posted_on <= r.to)
    if r.account_id:
        query = query.where(BankTransaction.account_id == r.account_id)
    if category_id:
        query = query.where(BankTransaction.category_id == category_id)
    if merchant_id:
        query = query.where(BankTransaction.merchant_id == merchant_id)
    if flow:
        query = query.where(BankTransaction.flow == flow)
    if review:
        query = query.where(BankTransaction.review_status == review)
    if q:
        query = query.where(BankTransaction.description.ilike(f"%{q}%"))
    rows = db.execute(query).unique().scalars().all()
    names = _category_names(db)
    return dict(total=len(rows), data=[txn_row(t, names) for t in rows])


def _get_txn(db: Session, txn_id: int) -> BankTransaction:
    t = db.execute(_txn_query().where(BankTransaction.id == txn_id)).unique().scalar_one_or_none()
    if not t:
        raise HTTPException(404, "That transaction does not exist.")
    return t


def _txn_detail(db: Session, t: BankTransaction) -> dict:
    names = _category_names(db)
    out = txn_row(t, names)
    out["items"] = [dict(id=i.id, line_no=i.line_no, description=i.description, amount=f2(i.amount), category_id=i.category_id,
                         category=names[i.category_id], subcategory=i.subcategory, nature=i.nature) for i in t.items]
    out["unassigned"] = f2(abs(t.amount) - sum((i.amount for i in t.items), Decimal("0")))
    statement = db.get(Document, t.document_id) if t.document_id else None
    out["document_name"] = statement.file_name if statement else None  # the stored PDF this row came from
    inv = t.invoice
    out["invoice"] = None
    if inv:
        items = db.execute(select(InvoiceItem).where(InvoiceItem.invoice_id == inv.id).options(joinedload(InvoiceItem.product).joinedload(Product.category))
                           .order_by(InvoiceItem.line_no)).scalars().all()
        out["invoice"] = dict(id=inv.id, purchased_at=inv.purchased_at, item_count=inv.item_count, total_amount=f2(inv.total_amount), amount_paid=f2(inv.amount_paid),
                              document_id=inv.document_id, file_name=inv.source_file_name,
                              items=[dict(line_no=i.line_no, name=i.product.standard_name, receipt_text=i.receipt_text, quantity=i.quantity, net_amount=f2(i.net_amount),
                                          group=i.product.category.group_name, category=i.product.category.category_name) for i in items])
    return out


@router.get("/transactions/{txn_id}")
def transaction(txn_id: int, db: Session = Depends(get_db)):
    return _txn_detail(db, _get_txn(db, txn_id))


class TxnPatch(BaseModel):
    category_id: int | None = None
    subcategory: str | None = Field(None, max_length=160)
    nature: str | None = None
    frequency: str | None = None
    merchant_name: str | None = Field(None, max_length=160)
    note: str | None = Field(None, max_length=500)
    confirm: bool = False  # mark as reviewed
    save_rule: bool = False  # remember this for future statements
    rule_keyword: str | None = Field(None, max_length=160)
    apply_to_similar: bool = True  # with save_rule: also re-tag other rows the rule matches that were not set by hand


@router.patch("/transactions/{txn_id}")
def update_transaction(txn_id: int, body: TxnPatch, db: Session = Depends(get_db)):
    t = _get_txn(db, txn_id)
    sent = body.model_fields_set
    changed = False
    if body.merchant_name and body.merchant_name.strip():
        t.merchant = get_or_create_merchant(db, body.merchant_name)
        t.merchant_id = t.merchant.id
        changed = True
    cat = db.get(Category, body.category_id) if body.category_id else db.get(Category, t.category_id)
    if body.category_id:
        if not cat:
            raise HTTPException(400, "That category does not exist.")
        money_in = t.amount > 0
        if money_in and cat.kind == "expense" or not money_in and cat.kind == "income":
            raise HTTPException(400, f"{cat.name} is for money {'out' if money_in else 'in'}, but this is money {'in' if money_in else 'out'}.")
        if cat.id != t.category_id and "nature" not in sent:
            t.nature = cat.default_nature
        t.category_id, t.flow = cat.id, cat.kind
        changed = True
    if "subcategory" in sent:
        t.subcategory, changed = (body.subcategory or None), True
    if body.nature:
        if body.nature not in NATURES:
            raise HTTPException(400, "Unknown nature.")
        t.nature, changed = body.nature, True
    if body.frequency:
        t.frequency, changed = body.frequency, True
    if "note" in sent:
        t.note = body.note or None
    if changed:
        t.categorised_by = "user"
    if changed or body.confirm:
        t.review_status = "ok"

    retagged = 0
    if body.save_rule:
        keyword = (body.rule_keyword or t.ai_keyword or "").strip().upper()
        if not keyword or keyword not in t.description.upper():
            raise HTTPException(400, "The rule keyword must be text that appears in this transaction's description.")
        if len(keyword) < 3:
            raise HTTPException(400, "The rule keyword needs at least 3 characters.")
        merchant = t.merchant or get_or_create_merchant(db, t.subcategory or keyword.title())
        t.merchant_id = merchant.id
        direction = "credit" if t.amount > 0 else "debit"
        add_user_rule(db, keyword, merchant, cat, t.subcategory, t.nature, t.frequency, direction)
        if body.apply_to_similar:
            others = db.execute(select(BankTransaction).where(
                BankTransaction.id != t.id, func.upper(BankTransaction.description).contains(keyword), BankTransaction.categorised_by != "user",
                (BankTransaction.amount > 0) if direction == "credit" else (BankTransaction.amount < 0),
            )).scalars().all()
            for o in others:
                o.merchant_id, o.category_id, o.flow = merchant.id, cat.id, cat.kind
                o.subcategory, o.nature, o.frequency = t.subcategory, t.nature, t.frequency
                o.categorised_by, o.review_status = "rule", "ok"
                retagged += 1
    db.commit()
    out = _txn_detail(db, _get_txn(db, txn_id))
    out["retagged"] = retagged
    return out


class ItemIn(BaseModel):
    description: str = Field(min_length=1, max_length=200)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    category_id: int
    subcategory: str | None = Field(None, max_length=160)


@router.put("/transactions/{txn_id}/items")
def set_transaction_items(txn_id: int, items: list[ItemIn], db: Session = Depends(get_db)):
    """Break one payment down into the things bought (replaces any earlier breakdown; send [] to clear it).

    Items may add up to less than the payment: the rest stays in the transaction's own category."""
    t = _get_txn(db, txn_id)
    if t.flow != "expense":
        raise HTTPException(400, "Only expenses can be broken down into items.")
    if t.invoice:
        raise HTTPException(400, "This payment is linked to a receipt, which already lists what was bought.")
    total = sum((i.amount for i in items), Decimal("0"))
    if total > abs(t.amount):
        raise HTTPException(400, f"The items add up to ${total:,.2f}, more than the ${abs(t.amount):,.2f} paid.")
    cats = {c.id: c for c in db.execute(select(Category).where(Category.kind == "expense")).scalars()}
    for i in items:
        if i.category_id not in cats:
            raise HTTPException(400, f"Pick an expense category for {i.description!r}.")
    t.items.clear()
    db.flush()
    for n, i in enumerate(items, 1):
        t.items.append(TransactionItem(line_no=n, description=i.description.strip(), amount=i.amount, category_id=i.category_id,
                                       subcategory=(i.subcategory or "").strip() or None, nature=cats[i.category_id].default_nature))
    db.commit()
    return _txn_detail(db, _get_txn(db, txn_id))
