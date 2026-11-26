"""Shop receipts: the dataset the Coles spending pages read, and edits to products and links."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import BankTransaction, Invoice, InvoiceDiscount, InvoiceItem, Member, Product, ProductCategory, Retailer, Store
from ..security import current_user
from ..services import matching
from ..services.ledger import f2

router = APIRouter(prefix="/api/spending", tags=["spending"], dependencies=[Depends(current_user)])


def _n(x):
    return None if x is None else float(x)


@router.get("/dataset")
def dataset(db: Session = Depends(get_db)):
    """Every receipt table in one response, without the raw receipt text.

    Invoices also carry bank_transaction_id and match_status: linked, awaiting_statement or no_bank_match."""
    cover = matching.member_coverage(db)
    invoices = db.execute(select(Invoice).order_by(Invoice.purchased_at, Invoice.id)).scalars().all()
    items = db.execute(select(InvoiceItem).order_by(InvoiceItem.invoice_id, InvoiceItem.line_no)).scalars().all()
    item_id = {(i.invoice_id, i.line_no): i.id for i in items}
    return dict(
        meta=dict(currency="AUD", invoices=len(invoices)),
        members=[dict(member_id=m.id, full_name=m.full_name, display_name=m.display_name, is_active=m.is_active) for m in db.execute(select(Member).order_by(Member.id)).scalars()],
        retailers=[dict(retailer_id=r.id, retailer_name=r.retailer_name, legal_name=r.legal_name, abn=r.abn, website=r.website, merchant_id=r.merchant_id)
                   for r in db.execute(select(Retailer).order_by(Retailer.id)).scalars()],
        stores=[dict(store_id=s.id, retailer_id=s.retailer_id, store_number=s.store_number, store_name_printed=s.store_name_printed, store_name=s.store_name,
                     phone=s.phone, address=s.address, suburb=s.suburb, state=s.state, postcode=s.postcode) for s in db.execute(select(Store).order_by(Store.id)).scalars()],
        categories=[dict(category_id=c.id, key=c.key, group_name=c.group_name, category_name=c.category_name, subcategory_name=c.subcategory_name,
                         is_essential=c.is_essential, sort_order=c.sort_order) for c in db.execute(select(ProductCategory).order_by(ProductCategory.sort_order)).scalars()],
        products=[dict(product_id=p.id, retailer_id=p.retailer_id, receipt_name=p.receipt_name, size_text=p.size_text or None, standard_name=p.standard_name,
                       brand=p.brand, is_store_brand=p.is_store_brand, size_value=_n(p.size_value), size_unit=p.size_unit, is_sold_by_weight=p.is_sold_by_weight,
                       category_id=p.category_id, categorised_by=p.categorised_by, review_status=p.review_status, ai_confidence=p.ai_confidence)
                  for p in db.execute(select(Product).order_by(Product.id)).scalars()],
        invoices=[dict(invoice_id=i.id, member_id=i.member_id, store_id=i.store_id, invoice_number=i.invoice_number, register_no=i.register_no, receipt_no=i.receipt_no,
                       purchased_at=i.purchased_at, purchase_date=i.purchase_date, channel=i.channel, item_count=i.item_count, subtotal_amount=f2(i.subtotal_amount),
                       discount_amount=f2(i.discount_amount), total_amount=f2(i.total_amount), gst_amount=f2(i.gst_amount), total_savings=_n(i.total_savings),
                       flybuys_redeemed=f2(i.flybuys_redeemed), amount_paid=f2(i.amount_paid), payment_method=i.payment_method, source_file_name=i.source_file_name,
                       document_id=i.document_id, notes=i.notes, bank_transaction_id=i.bank_transaction_id, match_status=matching.match_status(i, cover)) for i in invoices],
        invoice_items=[dict(invoice_item_id=i.id, invoice_id=i.invoice_id, line_no=i.line_no, product_id=i.product_id, receipt_text=i.receipt_text, quantity=i.quantity,
                            unit_price=_n(i.unit_price), weight_kg=_n(i.weight_kg), price_per_kg=_n(i.price_per_kg), gross_amount=f2(i.gross_amount),
                            discount_amount=f2(i.discount_amount), discount_pct=_n(i.discount_pct), deal_text=i.deal_text, net_amount=f2(i.net_amount),
                            is_on_special=i.is_on_special, is_gst_applicable=i.is_gst_applicable, gst_amount=f2(i.gst_amount)) for i in items],
        invoice_discounts=[dict(invoice_discount_id=d.id, invoice_id=d.invoice_id, line_no=d.line_no, description=d.description, discount_type=d.discount_type,
                                deal_quantity=d.deal_quantity, deal_price=_n(d.deal_price), amount=f2(d.amount), allocation=d.allocation,
                                invoice_item_ids=[item_id[(d.invoice_id, n)] for n in d.item_line_nos if (d.invoice_id, n) in item_id])
                           for d in db.execute(select(InvoiceDiscount).order_by(InvoiceDiscount.invoice_id, InvoiceDiscount.line_no)).scalars()],
    )


@router.get("/product-categories")
def product_categories(db: Session = Depends(get_db)):
    """The group > category > subcategory list a receipt product can be filed under."""
    return [dict(category_id=c.id, key=c.key, group_name=c.group_name, category_name=c.category_name, subcategory_name=c.subcategory_name,
                 is_essential=c.is_essential) for c in db.execute(select(ProductCategory).order_by(ProductCategory.sort_order)).scalars()]


class ProductPatch(BaseModel):
    standard_name: str | None = Field(None, min_length=1, max_length=160)
    brand: str | None = Field(None, max_length=80)
    category_id: int | None = None
    confirm: bool = False
    apply_to_same_name: bool = True  # the same printed name in other pack sizes gets the same answer


@router.patch("/products/{product_id}")
def update_product(product_id: int, body: ProductPatch, db: Session = Depends(get_db)):
    p = db.get(Product, product_id)
    if not p:
        raise HTTPException(404, "That product does not exist.")
    if body.category_id and not db.get(ProductCategory, body.category_id):
        raise HTTPException(400, "That product category does not exist.")
    targets = [p]
    if body.apply_to_same_name:
        targets += db.execute(select(Product).where(Product.retailer_id == p.retailer_id, Product.receipt_name == p.receipt_name, Product.id != p.id)).scalars().all()
    sent = body.model_fields_set
    for t in targets:
        if body.standard_name:
            t.standard_name = body.standard_name.strip()
        if "brand" in sent:
            t.brand = (body.brand or "").strip() or None
            t.is_store_brand = t.brand == "Coles"
        if body.category_id:
            t.category_id = body.category_id
        if sent - {"confirm", "apply_to_same_name"}:
            t.categorised_by = "user"
        t.review_status = "ok"
    db.commit()
    return {"id": p.id, "updated": len(targets)}


class LinkIn(BaseModel):
    bank_transaction_id: int | None = None


@router.put("/invoices/{invoice_id}/link")
def link_invoice(invoice_id: int, body: LinkIn, db: Session = Depends(get_db)):
    """Bind a receipt to the bank transaction that paid for it by hand, or send null to unlink."""
    inv = db.get(Invoice, invoice_id)
    if not inv:
        raise HTTPException(404, "That receipt does not exist.")
    if body.bank_transaction_id is not None:
        t = db.get(BankTransaction, body.bank_transaction_id)
        if not t or t.flow != "expense":
            raise HTTPException(400, "Pick an expense transaction to link.")
        other = db.execute(select(Invoice).where(Invoice.bank_transaction_id == t.id, Invoice.id != inv.id)).scalar_one_or_none()
        if other:
            raise HTTPException(400, "That transaction is already linked to another receipt.")
        if t.items:
            raise HTTPException(400, "That transaction has a manual item breakdown. Clear it before linking a receipt.")
    inv.bank_transaction_id = body.bank_transaction_id
    db.commit()
    return {"id": inv.id, "bank_transaction_id": inv.bank_transaction_id, "match_status": matching.match_status(inv, matching.member_coverage(db))}
