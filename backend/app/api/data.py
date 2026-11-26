"""Getting data in and keeping it right: PDF upload, import history and the review queue."""
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from ..db import get_db
from ..models import BankAccount, BankTransaction, Category, Document, Invoice, Product, ProductCategory, Retailer, Store, User
from ..security import current_user
from ..services import ai, importer, matching, storage
from ..services.ledger import f2
from ..services.tagging import add_user_rule
from .common import CategoryNames, txn_row

router = APIRouter(prefix="/api", tags=["data"], dependencies=[Depends(current_user)])
MAX_BYTES = 20 * 1024 * 1024


@router.post("/imports")
async def upload(files: list[UploadFile] = File(...), dry_run: bool = Form(False), user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Upload bank statement and receipt PDFs. Each file is recognised, checked and imported on its own;
    one bad file never stops the others. dry_run=true shows what would happen and saves nothing."""
    loaded = []
    for f in files:
        data = await f.read()
        name = f.filename or "upload.pdf"
        if len(data) > MAX_BYTES:
            loaded.append((name, None, "This file is larger than 20 MB."))
        elif not data.startswith(b"%PDF"):
            loaded.append((name, None, "This is not a PDF file."))
        else:
            loaded.append((name, data, None))

    # statements first (oldest period first), then receipts, so receipts can link to their bank rows
    def order(item):
        name, data, err = item
        if data is None:
            return (2, "", name)
        try:
            from ..parsers import commbank, pdf_text
            text = pdf_text.extract_text(data)
            if pdf_text.detect_kind(text) == "bank_statement":
                return (0, str(commbank.parse(text).period_to or ""), name)
        except Exception:
            pass
        return (1, "", name)

    results = []
    for name, data, err in sorted(loaded, key=order):
        if data is None:
            results.append(importer.ImportResult(file_name=name, status="rejected", message=err).dict())
            continue
        results.append(importer.import_pdf(db, data, name, user_id=user.id, dry_run=dry_run).dict())
    counts = {s: sum(1 for r in results if r["status"] == s) for s in ("imported", "duplicate", "rejected", "preview")}
    return dict(results=results, counts=counts, ai=ai.status())


@router.get("/imports")
def import_history(db: Session = Depends(get_db)):
    docs = db.execute(select(Document).options(joinedload(Document.account).joinedload(BankAccount.member)).order_by(Document.created_at.desc(), Document.id.desc())).scalars().all()
    users = {u.id: u.display_name for u in db.execute(select(User)).scalars()}
    return [dict(id=d.id, kind=d.kind, file_name=d.file_name, status=d.status, message=d.message, account=d.account.member.display_name if d.account else None,
                 period_from=d.period_from, period_to=d.period_to, rows_total=d.rows_total, rows_new=d.rows_new, rows_duplicate=d.rows_duplicate,
                 size_bytes=d.size_bytes, uploaded_by=users.get(d.uploaded_by_id), created_at=d.created_at, has_file=bool(d.storage_key)) for d in docs]


@router.get("/imports/{document_id}/file")
def download(document_id: int, db: Session = Depends(get_db)):
    d = db.get(Document, document_id)
    if not d or not d.storage_key or not storage.exists(d.storage_key):
        raise HTTPException(404, "The original file is not stored.")
    safe = d.file_name.replace('"', "")
    return Response(storage.read(d.storage_key), media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{safe}"'})


# ------------------------------------------------------------------ review


def _review_counts(db: Session) -> dict:
    txns = db.execute(select(func.count()).select_from(BankTransaction).where(BankTransaction.review_status == "needs_review")).scalar()
    products = db.execute(select(func.count()).select_from(Product).where(Product.review_status == "needs_review")).scalar()
    cover = matching.member_coverage(db)
    unlinked = db.execute(select(Invoice).where(Invoice.bank_transaction_id.is_(None), Invoice.amount_paid > 0)).scalars().all()
    no_match = sum(1 for i in unlinked if matching.match_status(i, cover) == "no_bank_match")
    return dict(transactions=txns, products=products, receipts=no_match, count=txns + products + no_match)


@router.get("/review/count")
def review_count(db: Session = Depends(get_db)):
    return _review_counts(db)


@router.get("/review")
def review(db: Session = Depends(get_db)):
    """Everything waiting for a person: AI-suggested or uncategorised transactions, new products, and receipts with no bank match."""
    names = CategoryNames(db.execute(select(Category)).scalars())
    txns = db.execute(
        select(BankTransaction).where(BankTransaction.review_status == "needs_review")
        .options(joinedload(BankTransaction.merchant), joinedload(BankTransaction.account).joinedload(BankAccount.member), selectinload(BankTransaction.items),
                 joinedload(BankTransaction.invoice))
        .order_by(BankTransaction.posted_on.desc(), BankTransaction.id.desc())
    ).unique().scalars().all()
    products = db.execute(select(Product).where(Product.review_status == "needs_review").options(joinedload(Product.category)).order_by(Product.receipt_name)).scalars().all()
    cover = matching.member_coverage(db)
    stores = {s.id: s for s in db.execute(select(Store)).scalars()}
    shop_merchant = {r.id: r.merchant_id for r in db.execute(select(Retailer)).scalars()}
    unlinked = db.execute(select(Invoice).where(Invoice.bank_transaction_id.is_(None), Invoice.amount_paid > 0).order_by(Invoice.purchased_at.desc())).scalars().all()
    receipts = [dict(invoice_id=i.id, purchase_date=i.purchase_date, store=stores[i.store_id].store_name, amount_paid=f2(i.amount_paid), item_count=i.item_count,
                     merchant_id=shop_merchant.get(stores[i.store_id].retailer_id), match_status=matching.match_status(i, cover)) for i in unlinked]
    return dict(
        counts=_review_counts(db), ai=ai.status(),
        transactions=[txn_row(t, names) for t in txns],
        products=[dict(product_id=p.id, receipt_name=p.receipt_name, size_text=p.size_text or None, standard_name=p.standard_name, brand=p.brand,
                       category_id=p.category_id, category=f"{p.category.group_name} > {p.category.category_name} > {p.category.subcategory_name}",
                       categorised_by=p.categorised_by, ai_confidence=p.ai_confidence) for p in products],
        receipts_no_match=[r for r in receipts if r["match_status"] == "no_bank_match"],
        receipts_awaiting=[r for r in receipts if r["match_status"] == "awaiting_statement"],
    )


class ConfirmIn(BaseModel):
    ids: list[int]
    save_rules: bool = True  # turn each confirmed AI suggestion into a rule, using the keyword it proposed


@router.post("/review/transactions/confirm")
def confirm_transactions(body: ConfirmIn, db: Session = Depends(get_db)):
    """Accept the current category of several transactions at once."""
    rows = db.execute(select(BankTransaction).where(BankTransaction.id.in_(body.ids)).options(joinedload(BankTransaction.merchant), joinedload(BankTransaction.category))).scalars().all()
    unc = db.execute(select(Category).where(Category.key == "uncategorised")).scalar_one()
    confirmed = rules = skipped = 0
    for t in rows:
        if t.category_id == unc.id:
            skipped += 1  # nothing to confirm: it still needs a category
            continue
        t.review_status = "ok"
        confirmed += 1
        if body.save_rules and t.ai_keyword and t.merchant:
            add_user_rule(db, t.ai_keyword, t.merchant, t.category, t.subcategory, t.nature, t.frequency, "credit" if t.amount > 0 else "debit")
            rules += 1
    db.commit()
    return dict(confirmed=confirmed, rules_saved=rules, skipped=skipped)


@router.post("/review/products/confirm")
def confirm_products(body: ConfirmIn, db: Session = Depends(get_db)):
    rows = db.execute(select(Product).where(Product.id.in_(body.ids))).scalars().all()
    for p in rows:
        p.review_status = "ok"
    db.commit()
    return dict(confirmed=len(rows))


@router.post("/review/categorise")
def run_categoriser(db: Session = Depends(get_db)):
    """Send everything still uncategorised to the AI. Suggestions are applied and stay in the review queue."""
    if not ai.status()["enabled"]:
        raise HTTPException(400, "AI is off. Add ANTHROPIC_API_KEY to the .env file and restart the API.")
    unc = db.execute(select(Category).where(Category.key == "uncategorised")).scalar_one()
    txns = db.execute(select(BankTransaction).where(BankTransaction.category_id == unc.id)).scalars().all()
    other = db.execute(select(ProductCategory).where(ProductCategory.key == "other")).scalar_one()
    prods = db.execute(select(Product).where(Product.categorised_by == "none", Product.category_id == other.id)).scalars().all()
    errors = []
    t_out = importer.categorise_transactions(db, txns) if txns else None
    p_out = importer.categorise_products(db, prods) if prods else None
    for o in (t_out, p_out):
        if o is not None and o.error:
            errors.append(o.error)
    db.commit()
    return dict(transactions_sent=len(txns), transactions_suggested=sum(1 for t in txns if t.categorised_by == "ai"),
                products_sent=len(prods), products_suggested=sum(1 for p in prods if p.categorised_by == "ai"), errors=errors)
