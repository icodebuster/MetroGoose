"""Planning: weekly run-rate, bills, projections, savings and one-time costs."""
import datetime as dt
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import IncomeSource, Member, RecurringBill
from ..security import current_user
from ..services import ledger
from ..services.tagging import get_or_create_merchant
from .common import Range

router = APIRouter(prefix="/api/planning", tags=["planning"], dependencies=[Depends(current_user)])
CADENCES = ("every_n_days", "monthly", "quarterly")


@router.get("/run-rate")
def run_rate(db: Session = Depends(get_db)):
    """Fixed and variable living costs per week, against regular income. The cost estimator starts from this."""
    ctx = ledger.context(db)
    return ledger.run_rate(db, ctx, ledger.load_entries(db, ctx))


@router.get("/bills")
def bills(db: Session = Depends(get_db)):
    """The bill schedule, what is due next, bills that look missed, and the balance projection."""
    ctx = ledger.context(db)
    return ledger.bills(db, ctx, ledger.load_entries(db, ctx))


@router.get("/savings")
def savings(r: Range = Depends(), db: Session = Depends(get_db)):
    """Savings brought in (and sent back out), and one-time costs."""
    ctx = ledger.context(db)
    entries = ledger.in_range(ledger.load_entries(db, ctx), r.frm, r.to, r.account_id)
    return dict(savings=ledger.savings(entries), one_time=ledger.one_time(entries), totals=ledger.totals(entries))


class BillIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    kind: str = "bill"
    merchant_name: str | None = Field(None, max_length=160)
    member_id: int | None = None
    cadence: str
    amount: Decimal | None = Field(None, ge=0, max_digits=12, decimal_places=2)
    every_days: int | None = Field(None, ge=1, le=366)
    anchor_date: dt.date | None = None
    day_of_month: int | None = Field(None, ge=1, le=31)
    note: str | None = Field(None, max_length=255)
    is_active: bool = True


def _apply_bill(db: Session, b: RecurringBill, body: BillIn) -> None:
    if body.cadence not in CADENCES:
        raise HTTPException(400, "Cadence must be every_n_days, monthly or quarterly.")
    if body.cadence == "every_n_days" and not (body.every_days and body.anchor_date and body.amount is not None):
        raise HTTPException(400, "A bill paid every so many days needs the number of days, a known payment date and an amount.")
    if body.cadence == "quarterly" and not (body.anchor_date and body.amount is not None):
        raise HTTPException(400, "A quarterly bill needs its next due date and an amount.")
    if body.cadence == "monthly" and not body.day_of_month:
        raise HTTPException(400, "A monthly bill needs the day of the month it is usually paid.")
    if body.member_id and not db.get(Member, body.member_id):
        raise HTTPException(400, "That household member does not exist.")
    clash = db.execute(select(RecurringBill).where(RecurringBill.name == body.name.strip(), RecurringBill.id != (b.id or 0))).scalar_one_or_none()
    if clash:
        raise HTTPException(400, "Another bill already has that name.")
    b.name, b.kind, b.member_id, b.cadence, b.amount = body.name.strip(), body.kind if body.kind in ("rent", "bill") else "bill", body.member_id, body.cadence, body.amount
    b.every_days, b.anchor_date, b.day_of_month, b.note, b.is_active = body.every_days, body.anchor_date, body.day_of_month, body.note, body.is_active
    if body.merchant_name and body.merchant_name.strip():
        b.merchant_id = get_or_create_merchant(db, body.merchant_name).id


@router.post("/bills", status_code=201)
def create_bill(body: BillIn, db: Session = Depends(get_db)):
    b = RecurringBill()
    _apply_bill(db, b, body)
    db.add(b)
    db.commit()
    return {"id": b.id}


@router.put("/bills/{bill_id}")
def update_bill(bill_id: int, body: BillIn, db: Session = Depends(get_db)):
    b = db.get(RecurringBill, bill_id)
    if not b:
        raise HTTPException(404, "That bill does not exist.")
    _apply_bill(db, b, body)
    db.commit()
    return {"id": b.id}


@router.delete("/bills/{bill_id}", status_code=204)
def delete_bill(bill_id: int, db: Session = Depends(get_db)):
    b = db.get(RecurringBill, bill_id)
    if not b:
        raise HTTPException(404, "That bill does not exist.")
    db.delete(b)
    db.commit()


class IncomeIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    member_id: int | None = None
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    cadence: str = "weekly"
    weekday: int | None = Field(None, ge=0, le=6)
    is_active: bool = True


@router.get("/income-sources")
def income_sources(db: Session = Depends(get_db)):
    rows = db.execute(select(IncomeSource).order_by(IncomeSource.id)).scalars().all()
    return [dict(id=i.id, name=i.name, member_id=i.member_id, who=i.member.display_name if i.member else "", amount=float(i.amount), cadence=i.cadence,
                 weekday=i.weekday, is_active=i.is_active) for i in rows]


def _apply_income(db: Session, i: IncomeSource, body: IncomeIn) -> None:
    if body.cadence not in ("weekly", "fortnightly", "monthly"):
        raise HTTPException(400, "Cadence must be weekly, fortnightly or monthly.")
    clash = db.execute(select(IncomeSource).where(IncomeSource.name == body.name.strip(), IncomeSource.id != (i.id or 0))).scalar_one_or_none()
    if clash:
        raise HTTPException(400, "Another income source already has that name.")
    i.name, i.member_id, i.amount, i.cadence, i.weekday, i.is_active = body.name.strip(), body.member_id, body.amount, body.cadence, body.weekday, body.is_active


@router.post("/income-sources", status_code=201)
def create_income(body: IncomeIn, db: Session = Depends(get_db)):
    i = IncomeSource()
    _apply_income(db, i, body)
    db.add(i)
    db.commit()
    return {"id": i.id}


@router.put("/income-sources/{income_id}")
def update_income(income_id: int, body: IncomeIn, db: Session = Depends(get_db)):
    i = db.get(IncomeSource, income_id)
    if not i:
        raise HTTPException(404, "That income source does not exist.")
    _apply_income(db, i, body)
    db.commit()
    return {"id": i.id}


@router.delete("/income-sources/{income_id}", status_code=204)
def delete_income(income_id: int, db: Session = Depends(get_db)):
    i = db.get(IncomeSource, income_id)
    if not i:
        raise HTTPException(404, "That income source does not exist.")
    db.delete(i)
    db.commit()
