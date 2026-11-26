"""Settings: categories, tagging rules, merchants, household, accounts, users."""
import datetime as dt

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from ..db import get_db
from ..models import BankAccount, BankTransaction, Category, Document, IncomeSource, Invoice, Member, Merchant, RecurringBill, Rule, Setting, TransactionItem, User
from ..security import current_user, hash_password
from ..services import ai, ledger
from ..services.tagging import get_or_create_merchant

router = APIRouter(prefix="/api/settings", tags=["settings"], dependencies=[Depends(current_user)])
KINDS = ("income", "expense")  # savings and transfer categories are built in
TONES = ("brand", "violet", "amber", "blue", "orange", "green", "red", "gray")


# ------------------------------------------------------------------ categories


class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    kind: str = "expense"
    default_nature: str = "variable"
    tone: str | None = None
    description: str | None = Field(None, max_length=255)


@router.get("/categories")
def categories(db: Session = Depends(get_db)):
    used = dict(db.execute(select(BankTransaction.category_id, func.count()).group_by(BankTransaction.category_id)).all())
    used_items = dict(db.execute(select(TransactionItem.category_id, func.count()).group_by(TransactionItem.category_id)).all())
    rules = dict(db.execute(select(Rule.category_id, func.count()).group_by(Rule.category_id)).all())
    rows = db.execute(select(Category).order_by(Category.sort_order, Category.name)).scalars().all()
    return [dict(id=c.id, key=c.key, name=c.name, kind=c.kind, default_nature=c.default_nature, tone=c.tone, sort_order=c.sort_order, is_system=c.is_system,
                 description=c.description, transactions=used.get(c.id, 0) + used_items.get(c.id, 0), rules=rules.get(c.id, 0)) for c in rows]


def _check_category(db: Session, body: CategoryIn, cat_id: int | None, kind: str) -> None:
    # only expenses have a nature to choose; income, savings and transfer categories keep their own
    if kind == "expense" and body.default_nature not in ("fixed", "variable", "one_time"):
        raise HTTPException(400, "Nature must be fixed, variable or one_time.")
    if body.tone and body.tone not in TONES:
        raise HTTPException(400, "Unknown colour.")
    clash = db.execute(select(Category).where(func.lower(Category.name) == body.name.strip().lower(), Category.id != (cat_id or 0))).scalar_one_or_none()
    if clash:
        raise HTTPException(400, "A category with that name already exists.")


@router.post("/categories", status_code=201)
def create_category(body: CategoryIn, db: Session = Depends(get_db)):
    if body.kind not in KINDS:
        raise HTTPException(400, "A new category is either income or expense.")
    _check_category(db, body, None, body.kind)
    top = db.execute(select(func.max(Category.sort_order)).where(Category.key.is_distinct_from("uncategorised"))).scalar() or 0
    c = Category(name=body.name.strip(), kind=body.kind, default_nature=body.default_nature if body.kind == "expense" else "variable", tone=body.tone,
                 description=body.description, sort_order=top + 5, is_system=False)
    db.add(c)
    db.commit()
    return {"id": c.id}


@router.put("/categories/{category_id}")
def update_category(category_id: int, body: CategoryIn, db: Session = Depends(get_db)):
    c = db.get(Category, category_id)
    if not c:
        raise HTTPException(404, "That category does not exist.")
    _check_category(db, body, c.id, c.kind)
    c.name, c.tone, c.description = body.name.strip(), body.tone, body.description
    if c.kind == "expense":
        c.default_nature = body.default_nature
    db.commit()
    return {"id": c.id}


@router.delete("/categories/{category_id}", status_code=204)
def delete_category(category_id: int, db: Session = Depends(get_db)):
    c = db.get(Category, category_id)
    if not c:
        raise HTTPException(404, "That category does not exist.")
    if c.is_system:
        raise HTTPException(400, "Built-in categories cannot be deleted.")
    n = db.execute(select(func.count()).select_from(BankTransaction).where(BankTransaction.category_id == c.id)).scalar()
    n += db.execute(select(func.count()).select_from(TransactionItem).where(TransactionItem.category_id == c.id)).scalar()
    n += db.execute(select(func.count()).select_from(Rule).where(Rule.category_id == c.id)).scalar()
    if n:
        raise HTTPException(400, f"{n} transaction(s) or rule(s) still use this category. Move them to another category first.")
    for m in db.execute(select(Merchant).where(Merchant.category_id == c.id)).scalars():
        m.category_id = None
    db.delete(c)
    db.commit()


# ------------------------------------------------------------------ rules


class RuleIn(BaseModel):
    keyword: str = Field(min_length=3, max_length=160)
    keyword2: str | None = Field(None, max_length=160)
    direction: str = "debit"
    date_to: dt.date | None = None
    merchant_name: str = Field(min_length=1, max_length=160)
    category_id: int
    subcategory: str | None = Field(None, max_length=160)
    nature: str = "variable"
    frequency: str = "Ad hoc"
    is_active: bool = True


@router.get("/rules")
def rules(db: Session = Depends(get_db)):
    rows = db.execute(select(Rule).options(joinedload(Rule.merchant), joinedload(Rule.category)).order_by(Rule.priority, Rule.id)).scalars().all()
    return [dict(id=r.id, priority=r.priority, keyword=r.keyword, keyword2=r.keyword2, direction=r.direction, date_to=r.date_to, merchant_id=r.merchant_id,
                 merchant=r.merchant.name, category_id=r.category_id, category=r.category.name, subcategory=r.subcategory, nature=r.nature, frequency=r.frequency,
                 source=r.source, is_active=r.is_active) for r in rows]


def _apply_rule(db: Session, r: Rule, body: RuleIn) -> None:
    if body.direction not in ("any", "credit", "debit"):
        raise HTTPException(400, "Direction must be any, credit or debit.")
    cat = db.get(Category, body.category_id)
    if not cat:
        raise HTTPException(400, "That category does not exist.")
    r.keyword, r.keyword2 = body.keyword.strip().upper(), (body.keyword2 or "").strip().upper() or None
    r.direction, r.date_to, r.category_id = body.direction, body.date_to, cat.id
    r.merchant_id = get_or_create_merchant(db, body.merchant_name, cat.id if cat.kind == "expense" else None).id
    r.subcategory, r.nature, r.frequency, r.is_active = (body.subcategory or "").strip() or None, body.nature, body.frequency, body.is_active


@router.post("/rules", status_code=201)
def create_rule(body: RuleIn, db: Session = Depends(get_db)):
    lowest = db.execute(select(func.min(Rule.priority))).scalar() or 10
    r = Rule(priority=lowest - 1, source="user")  # new rules are tried first
    _apply_rule(db, r, body)
    db.add(r)
    db.commit()
    return {"id": r.id}


@router.put("/rules/{rule_id}")
def update_rule(rule_id: int, body: RuleIn, db: Session = Depends(get_db)):
    r = db.get(Rule, rule_id)
    if not r:
        raise HTTPException(404, "That rule does not exist.")
    _apply_rule(db, r, body)
    if r.source == "ai":
        r.source = "user"
    db.commit()
    return {"id": r.id}


@router.delete("/rules/{rule_id}", status_code=204)
def delete_rule(rule_id: int, db: Session = Depends(get_db)):
    r = db.get(Rule, rule_id)
    if not r:
        raise HTTPException(404, "That rule does not exist.")
    db.delete(r)
    db.commit()


@router.post("/rules/reapply")
def reapply_rules(db: Session = Depends(get_db)):
    """Run the rules over every transaction that was not set by hand. Use after editing rules."""
    from ..services.tagging import Tagger

    tagger = Tagger(db)
    changed = 0
    rows = db.execute(select(BankTransaction).where(BankTransaction.categorised_by.in_(("rule", "none")))).scalars().all()
    for t in rows:
        tag = tagger.tag(t.description, t.amount, t.posted_on)
        new = (tag.merchant_id, tag.category_id, tag.subcategory, tag.nature, tag.frequency)
        if new != (t.merchant_id, t.category_id, t.subcategory, t.nature, t.frequency):
            t.merchant_id, t.category_id, t.subcategory, t.nature, t.frequency = new
            t.flow = tag.flow
            unknown = tag.category_id == tagger.uncategorised.id
            t.categorised_by, t.review_status = ("none", "needs_review") if unknown else ("rule", "ok")
            changed += 1
    db.commit()
    return dict(checked=len(rows), changed=changed)


# ------------------------------------------------------------------ household


class AccountIn(BaseModel):
    member_id: int
    number_last4: str = Field(pattern=r"^\d{4}$")
    bank: str = Field("CommBank", max_length=80)
    account_type: str | None = Field(None, max_length=80)


class MemberIn(BaseModel):
    display_name: str = Field(min_length=1, max_length=80)
    full_name: str | None = Field(None, max_length=160)


class UserIn(BaseModel):
    email: str = Field(min_length=3, max_length=254, pattern=r"^[^@\s]+@[^@\s]+$")
    display_name: str = Field(min_length=1, max_length=80)
    member_id: int | None = None
    password: str | None = Field(None, min_length=10, max_length=200)
    is_active: bool = True


class GeneralIn(BaseModel):
    average_from: dt.date | None = None
    projection_months: int | None = Field(None, ge=1, le=12)
    receipt_member: str | None = None
    location: str | None = Field(None, max_length=120)  # town or region, given to the AI to recognise local shops


@router.get("/household")
def household(db: Session = Depends(get_db)):
    ctx = ledger.context(db)
    return dict(
        members=[dict(id=m.id, display_name=m.display_name, full_name=m.full_name) for m in db.execute(select(Member).order_by(Member.id)).scalars()],
        accounts=ledger.balances(db, ctx),
        users=[dict(id=u.id, email=u.email, display_name=u.display_name, member_id=u.member_id, is_active=u.is_active, last_login_at=u.last_login_at)
               for u in db.execute(select(User).order_by(User.id)).scalars()],
        # average_from is what the figures use: the saved date, or the first day loaded until one is saved
        general=dict(average_from=str(ctx.average_from), projection_months=ledger.get_setting(db, "projection_months", 3),
                     receipt_member=ledger.get_setting(db, "receipt_member"), location=ledger.get_setting(db, "location")),
    )


@router.get("/setup")
def setup(db: Session = Depends(get_db)):
    """What this install has so far, for the getting-started checklist on a new household."""
    def count(model, *where) -> int:
        return db.execute(select(func.count()).select_from(model).where(*where)).scalar()

    return dict(
        members=count(Member), accounts=count(BankAccount),
        statements=count(Document, Document.kind == "bank_statement", Document.status == "imported"), receipts=count(Invoice),
        bills=count(RecurringBill), income_sources=count(IncomeSource),
        averages_set=ledger.get_setting(db, "average_from") is not None, ai=ai.status()["enabled"],
    )


@router.put("/general")
def update_general(body: GeneralIn, db: Session = Depends(get_db)):
    values = dict(average_from=str(body.average_from) if body.average_from else None, projection_months=body.projection_months, receipt_member=body.receipt_member,
                  location=body.location.strip() if body.location is not None else None)
    if body.receipt_member and not db.execute(select(Member).where(Member.display_name == body.receipt_member)).scalar_one_or_none():
        raise HTTPException(400, "That household member does not exist.")
    for k, v in values.items():
        if v is None:
            continue
        row = db.get(Setting, k)
        if row:
            row.value = v
        else:
            db.add(Setting(key=k, value=v))
    db.commit()
    return {"ok": True}


@router.post("/members", status_code=201)
def create_member(body: MemberIn, db: Session = Depends(get_db)):
    if db.execute(select(Member).where(func.lower(Member.display_name) == body.display_name.strip().lower())).scalar_one_or_none():
        raise HTTPException(400, "Someone with that name is already in the household.")
    m = Member(display_name=body.display_name.strip(), full_name=body.full_name)
    db.add(m)
    db.commit()
    return {"id": m.id}


@router.post("/accounts", status_code=201)
def create_account(body: AccountIn, db: Session = Depends(get_db)):
    if not db.get(Member, body.member_id):
        raise HTTPException(400, "That household member does not exist.")
    if db.execute(select(BankAccount).where(BankAccount.number_last4 == body.number_last4)).scalar_one_or_none():
        raise HTTPException(400, "An account ending in those digits already exists.")
    a = BankAccount(member_id=body.member_id, number_last4=body.number_last4, bank=body.bank, account_type=body.account_type)
    db.add(a)
    db.commit()
    return {"id": a.id}


@router.post("/users", status_code=201)
def create_user(body: UserIn, db: Session = Depends(get_db)):
    if not body.password:
        raise HTTPException(400, "A new user needs a password of at least 10 characters.")
    if db.execute(select(User).where(User.email == body.email.lower())).scalar_one_or_none():
        raise HTTPException(400, "A user with that email already exists.")
    u = User(email=body.email.lower(), display_name=body.display_name.strip(), member_id=body.member_id, password_hash=hash_password(body.password))
    db.add(u)
    db.commit()
    return {"id": u.id}


@router.put("/users/{user_id}")
def update_user(user_id: int, body: UserIn, me: User = Depends(current_user), db: Session = Depends(get_db)):
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(404, "That user does not exist.")
    if db.execute(select(User).where(User.email == body.email.lower(), User.id != u.id)).scalar_one_or_none():
        raise HTTPException(400, "A user with that email already exists.")
    if u.id == me.id and not body.is_active:
        raise HTTPException(400, "You cannot deactivate your own sign-in.")
    u.email, u.display_name, u.member_id, u.is_active = body.email.lower(), body.display_name.strip(), body.member_id, body.is_active
    if body.password:
        u.password_hash = hash_password(body.password)
    db.commit()
    return {"id": u.id}
