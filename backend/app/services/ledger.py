"""The ledger: one list of money movements, and every figure the app shows worked out from it.

An entry is one of:
  - a bank transaction
  - one item of a bank transaction that was broken down by hand (plus the unassigned remainder)
  - a shop receipt whose bank statement is not loaded yet (provisional, so the month is not understated)

Rules that hold everywhere:
  - internal transfers between the household's own accounts are left out of income and expenses
  - savings brought in from elsewhere are money in, never income
  - one-time costs are kept out of averages and projections
  - averages start at the average_from setting and each account is averaged over its own coverage

Built-in categories are found by their key (groceries, salary, shopping), never by name.
"""
from __future__ import annotations

import calendar
import datetime as dt
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from ..models import BankAccount, BankTransaction, Category, IncomeSource, Invoice, RecurringBill, Retailer, Setting, Store
from . import matching

ZERO = Decimal("0")


def f2(x) -> float:
    return round(float(x), 2)


@dataclass
class Entry:
    id: str
    source: str  # bank | item | receipt
    txn_id: int | None
    invoice_id: int | None
    date: dt.date
    account_id: int | None
    member: str
    description: str
    merchant_id: int | None
    merchant: str
    amount: Decimal  # negative = money out
    flow: str
    category_id: int
    category: str
    subcategory: str
    nature: str
    frequency: str
    provisional: bool = False
    category_key: str | None = None  # set for built-in categories

    @property
    def month(self) -> str:
        return self.date.strftime("%Y-%m")

    @property
    def out(self) -> Decimal:
        return -self.amount


@dataclass
class Context:
    """Settings and coverage every calculation needs."""

    accounts: list[BankAccount]
    cover: dict[int, dt.date]  # account id -> last day its statements cover
    average_from: dt.date
    projection_months: int
    max_date: dt.date  # the latest day any statement covers
    min_date: dt.date

    def weeks(self, account_id: int | None, to: dt.date | None = None) -> float:
        end = self.cover.get(account_id)
        if end is None:
            return 0.0
        end = min(to, end) if to else end
        return max((end - self.average_from).days + 1, 0) / 7


def get_setting(db: Session, key: str, default=None):
    row = db.get(Setting, key)
    return row.value if row is not None and row.value is not None else default


def context(db: Session) -> Context:
    accounts = db.execute(select(BankAccount).where(BankAccount.is_active).options(joinedload(BankAccount.member)).order_by(BankAccount.id)).scalars().all()
    cover = {a.id: a.covered_to for a in accounts if a.covered_to}
    today = dt.date.today()
    starts = [a.covered_from for a in accounts if a.covered_from]
    min_date = min(starts) if starts else today
    average_from = get_setting(db, "average_from")  # until it is set, averages run over everything loaded
    return Context(
        accounts=accounts, cover=cover,
        average_from=dt.date.fromisoformat(average_from) if average_from else min_date,
        projection_months=int(get_setting(db, "projection_months", 3)),
        max_date=max(cover.values()) if cover else today,
        min_date=min_date,
    )


def load_entries(db: Session, ctx: Context | None = None, include_provisional: bool = True) -> list[Entry]:
    ctx = ctx or context(db)
    cats = {c.id: c for c in db.execute(select(Category)).scalars()}
    txns = db.execute(
        select(BankTransaction)
        .options(joinedload(BankTransaction.merchant), joinedload(BankTransaction.account).joinedload(BankAccount.member), selectinload(BankTransaction.items))
        .order_by(BankTransaction.posted_on, BankTransaction.account_id, BankTransaction.seq)
    ).scalars().all()
    out: list[Entry] = []
    for t in txns:
        merchant = t.merchant.name if t.merchant else (t.description[:40] or "Unknown")
        base = dict(txn_id=t.id, invoice_id=None, date=t.posted_on, account_id=t.account_id, member=t.account.member.display_name,
                    merchant_id=t.merchant_id, merchant=merchant, frequency=t.frequency)
        if t.items and t.flow == "expense":
            assigned = ZERO
            for it in t.items:
                c = cats[it.category_id]
                assigned += it.amount
                out.append(Entry(id=f"i{it.id}", source="item", description=it.description, amount=-it.amount, flow="expense", category_id=c.id,
                                 category=c.name, category_key=c.key, subcategory=it.subcategory or it.description, nature=it.nature, **base))
            rest = -t.amount - assigned
            if rest > 0:
                out.append(Entry(id=f"t{t.id}", source="bank", description=t.description, amount=-rest, flow="expense", category_id=t.category_id,
                                 category=cats[t.category_id].name, category_key=cats[t.category_id].key, subcategory=t.subcategory or merchant,
                                 nature=t.nature, **base))
            continue
        out.append(Entry(id=f"t{t.id}", source="bank", description=t.description, amount=t.amount, flow=t.flow, category_id=t.category_id,
                         category=cats[t.category_id].name, category_key=cats[t.category_id].key, subcategory=t.subcategory or merchant,
                         nature=t.nature, **base))
    if include_provisional:
        out.extend(provisional_receipts(db, ctx, cats))
    out.sort(key=lambda e: (e.date, e.id))
    return out


def provisional_receipts(db: Session, ctx: Context, cats: dict[int, Category]) -> list[Entry]:
    """Receipts paid by card whose bank statement is not loaded yet. They count as spending now and
    stop being provisional the moment the statement arrives and links to them."""
    groceries = next((c for c in cats.values() if c.key == "groceries"), None)
    if groceries is None:
        return []
    member_cover = matching.member_coverage(db)
    member_account = {}
    for a in ctx.accounts:
        member_account.setdefault(a.member_id, a)
    retailers = {r.id: r for r in db.execute(select(Retailer)).scalars()}
    stores = {s.id: s for s in db.execute(select(Store)).scalars()}
    out = []
    invoices = db.execute(select(Invoice).where(Invoice.bank_transaction_id.is_(None), Invoice.amount_paid > 0).options(joinedload(Invoice.member))).scalars().all()
    for inv in invoices:
        if matching.match_status(inv, member_cover) != "awaiting_statement":
            continue
        store = stores[inv.store_id]
        retailer = retailers[store.retailer_id]
        acct = member_account.get(inv.member_id)
        out.append(Entry(
            id=f"r{inv.id}", source="receipt", txn_id=None, invoice_id=inv.id, date=inv.purchase_date, account_id=acct.id if acct else None,
            member=inv.member.display_name, description=f"{store.store_name} receipt {inv.receipt_no} (awaiting statement)",
            merchant_id=retailer.merchant_id, merchant=retailer.retailer_name, amount=-inv.amount_paid, flow="expense",
            category_id=groceries.id, category=groceries.name, category_key=groceries.key, subcategory=retailer.retailer_name, nature="variable",
            frequency="Weekly", provisional=True,
        ))
    return out


def in_range(entries: list[Entry], frm: dt.date | None, to: dt.date | None, account_id: int | None = None) -> list[Entry]:
    return [e for e in entries if (frm is None or e.date >= frm) and (to is None or e.date <= to) and (account_id is None or e.account_id == account_id)]


def months_between(entries: list[Entry]) -> list[str]:
    if not entries:
        return []
    a, b = min(e.date for e in entries), max(e.date for e in entries)
    out, y, m = [], a.year, a.month
    while (y, m) <= (b.year, b.month):
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def S(it) -> Decimal:
    return sum(it, ZERO)


# ------------------------------------------------------------------ balances and coverage


def balances(db: Session, ctx: Context) -> list[dict]:
    out = []
    for a in ctx.accounts:
        last = db.execute(
            select(BankTransaction).where(BankTransaction.account_id == a.id).order_by(BankTransaction.posted_on.desc(), BankTransaction.seq.desc()).limit(1)
        ).scalar_one_or_none()
        out.append(dict(id=a.id, member=a.member.display_name, member_id=a.member_id, bank=a.bank, account_type=a.account_type, holder_name=a.holder_name,
                        number_last4=a.number_last4, bsb=a.bsb, covered_from=a.covered_from, covered_to=a.covered_to,
                        balance=f2(last.balance) if last else 0.0, behind=bool(a.covered_to and a.covered_to < ctx.max_date)))
    return out


# ------------------------------------------------------------------ overview


def totals(entries: list[Entry]) -> dict:
    exp = [e for e in entries if e.flow == "expense"]
    t = dict(
        income=S(e.amount for e in entries if e.flow == "income"),
        salary=S(e.amount for e in entries if e.category_key == "salary"),
        savings_in=S(e.amount for e in entries if e.flow == "savings_in"),
        savings_out=S(e.out for e in entries if e.flow == "savings_out"),
        expenses=S(e.out for e in exp),
        living=S(e.out for e in exp if e.nature != "one_time"),
        one_time=S(e.out for e in exp if e.nature == "one_time"),
        provisional=S(e.out for e in exp if e.provisional),
    )
    t["money_in"] = t["income"] + t["savings_in"]
    t["money_out"] = t["expenses"] + t["savings_out"]
    t["net"] = t["money_in"] - t["money_out"]
    t["income_minus_living"] = t["income"] - t["living"]
    return {k: f2(v) for k, v in t.items()}


def monthly(entries: list[Entry]) -> list[dict]:
    out = []
    for m in months_between(entries):
        R = [e for e in entries if e.month == m]
        row = totals(R)
        row["month"] = m
        out.append(row)
    return out


def money_flow(entries: list[Entry], top: int = 9) -> dict:
    """Sankey data: where money came from, and where it went. Three columns: sources, the household, destinations."""
    sources: dict[str, Decimal] = defaultdict(lambda: ZERO)
    dests: dict[str, Decimal] = defaultdict(lambda: ZERO)
    for e in entries:
        if e.flow in ("income", "savings_in"):
            sources[e.category] += e.amount
        elif e.flow == "expense":
            dests[e.category] += e.out
        elif e.flow == "savings_out":
            dests[e.category] += e.out
    money_in, money_out = S(sources.values()), S(dests.values())
    ranked = sorted(dests.items(), key=lambda kv: -kv[1])
    if len(ranked) > top:
        ranked = ranked[:top - 1] + [("Other spending", S(v for _, v in ranked[top - 1:]))]
    if money_in > money_out:
        ranked.append(("Kept in accounts", money_in - money_out))
    elif money_out > money_in:
        sources["From existing balance"] = money_out - money_in
    hub = "Household accounts"
    nodes = [dict(id=f"s:{k}", label=k, column=0, kind="source") for k, v in sorted(sources.items(), key=lambda kv: -kv[1]) if v > 0]
    nodes.append(dict(id="hub", label=hub, column=1, kind="hub"))
    nodes += [dict(id=f"d:{k}", label=k, column=2, kind="kept" if k == "Kept in accounts" else "destination") for k, v in ranked if v > 0]
    links = [dict(source=f"s:{k}", target="hub", value=f2(v)) for k, v in sources.items() if v > 0]
    links += [dict(source="hub", target=f"d:{k}", value=f2(v)) for k, v in ranked if v > 0]
    return dict(nodes=nodes, links=links, money_in=f2(money_in), money_out=f2(money_out))


# ------------------------------------------------------------------ income and expenses


def income_breakdown(entries: list[Entry]) -> dict:
    ms = months_between(entries)
    groups: dict[tuple[str, str, str], dict] = {}
    for e in entries:
        if e.flow not in ("income", "savings_in"):
            continue
        g = groups.setdefault((e.flow, e.category, e.merchant), dict(flow=e.flow, category=e.category, category_id=e.category_id, source=e.merchant,
                                                                      merchant_id=e.merchant_id, count=0, total=ZERO, months={m: ZERO for m in ms},
                                                                      first=e.date, last=e.date))
        g["count"] += 1
        g["total"] += e.amount
        g["months"][e.month] += e.amount
        g["last"] = max(g["last"], e.date)
    rows = sorted(groups.values(), key=lambda g: -g["total"])
    for g in rows:
        g["total"] = f2(g["total"])
        g["months"] = {m: f2(v) for m, v in g["months"].items()}
    return dict(months=ms, sources=rows)


def expenses_by_category(entries: list[Entry]) -> dict:
    exp = [e for e in entries if e.flow == "expense"]
    ms = months_between(entries)
    cats: dict[int, dict] = {}
    for e in exp:
        c = cats.setdefault(e.category_id, dict(category_id=e.category_id, category=e.category, total=ZERO, count=0, one_time=ZERO, provisional=ZERO,
                                                months={m: ZERO for m in ms}, subs={}, merchants={}))
        c["total"] += e.out
        c["count"] += 1
        c["months"][e.month] += e.out
        if e.nature == "one_time":
            c["one_time"] += e.out
        if e.provisional:
            c["provisional"] += e.out
        s = c["subs"].setdefault(e.subcategory, dict(subcategory=e.subcategory, total=ZERO, count=0, months={m: ZERO for m in ms}))
        s["total"] += e.out
        s["count"] += 1
        s["months"][e.month] += e.out
        mm = c["merchants"].setdefault(e.merchant, dict(merchant=e.merchant, merchant_id=e.merchant_id, total=ZERO, count=0))
        mm["total"] += e.out
        mm["count"] += 1
    total = S(c["total"] for c in cats.values())
    rows = sorted(cats.values(), key=lambda c: -c["total"])
    for c in rows:
        c["share"] = round(float(c["total"] / total * 100), 1) if total else 0.0
        for k in ("total", "one_time", "provisional"):
            c[k] = f2(c[k])
        c["months"] = {m: f2(v) for m, v in c["months"].items()}
        c["subs"] = sorted(({**s, "total": f2(s["total"]), "months": {m: f2(v) for m, v in s["months"].items()}} for s in c["subs"].values()), key=lambda s: -s["total"])
        c["merchants"] = sorted(({**m, "total": f2(m["total"])} for m in c["merchants"].values()), key=lambda m: -m["total"])
    return dict(months=ms, total=f2(total), categories=rows)


def merchants(entries: list[Entry]) -> dict:
    exp = [e for e in entries if e.flow == "expense"]
    ms = months_between(entries)
    rows: dict[str, dict] = {}
    for e in exp:
        r = rows.setdefault(e.merchant, dict(merchant=e.merchant, merchant_id=e.merchant_id, categories=set(), txns=set(), items=0, total=ZERO,
                                             months={m: ZERO for m in ms}, first=e.date, last=e.date))
        r["categories"].add(e.category)
        r["txns"].add(e.txn_id or e.id)
        r["items"] += 1
        r["total"] += e.out
        r["months"][e.month] += e.out
        r["last"] = max(r["last"], e.date)
    out = []
    for r in sorted(rows.values(), key=lambda r: -r["total"]):
        visits = len(r.pop("txns"))
        out.append({**r, "categories": sorted(r["categories"]), "visits": visits, "total": f2(r["total"]),
                    "avg_per_visit": f2(r["total"] / visits) if visits else 0.0, "months": {m: f2(v) for m, v in r["months"].items()}})
    return dict(months=ms, merchants=out)


# ------------------------------------------------------------------ run-rate: fixed and variable costs per week


def run_rate(db: Session, ctx: Context, entries: list[Entry]) -> dict:
    """Weekly living costs. Fixed costs come from the bill schedule; variable costs are averaged from
    real spending since average_from, each account over the weeks its own statements cover.
    Provisional receipts are left out so an account that is behind does not inflate the average."""
    exp = [e for e in entries if e.flow == "expense" and not e.provisional]
    since = [e for e in exp if e.date >= ctx.average_from]
    bills = db.execute(select(RecurringBill).where(RecurringBill.is_active).options(joinedload(RecurringBill.merchant), joinedload(RecurringBill.member))
                       .order_by(RecurringBill.id)).scalars().all()  # a fixed order, so the list does not shuffle between runs
    account_of_member = {}
    for a in ctx.accounts:
        account_of_member.setdefault(a.member_id, a.id)

    fixed, billed_merchants = [], set()
    for b in bills:
        billed_merchants.add(b.merchant_id)
        who = b.member.display_name if b.member else ""
        monthly_amount, note, basis = None, b.note or "", "Bill amount"
        if b.cadence == "every_n_days":
            weekly = float(b.amount or 0) * 7 / (b.every_days or 14)
        elif b.cadence == "quarterly":
            weekly = float(b.amount or 0) * 4 / 52
        elif b.amount is None:  # monthly, averaged from what the merchant really charged
            rr = [e for e in since if e.merchant_id == b.merchant_id]
            wk = ctx.weeks(account_of_member.get(b.member_id))
            weekly = float(S(e.out for e in rr)) / wk if wk else 0.0
            monthly_amount = weekly * 52 / 12
            basis = "Average of real bills"
            note = f"About ${monthly_amount:,.0f} a month, averaged from {len(rr)} bill{'s' if len(rr) != 1 else ''} since {ctx.average_from:%-d %b}" + \
                   (f". Last was ${rr[-1].out:,.2f}" if rr else "")
        else:
            weekly = float(b.amount) * 12 / 52
            monthly_amount = float(b.amount)
        fixed.append(dict(id=b.id, item=b.name, kind=b.kind, who=who, weekly=round(weekly, 2), basis=basis, note=note, cadence=b.cadence,
                          monthly_amount=round(monthly_amount, 2) if monthly_amount is not None else None))

    # fixed-nature spending that no scheduled bill covers (a subscription added later, for example) is still a fixed cost
    extra: dict[str, dict] = {}
    for e in since:
        if e.nature == "fixed" and e.merchant_id not in billed_merchants and ctx.weeks(e.account_id):
            x = extra.setdefault(e.subcategory, dict(weekly=0.0, who=set(), count=0, last=e.date, cover=ctx.cover[e.account_id]))
            x["weekly"] += float(e.out) / ctx.weeks(e.account_id)
            x["who"].add(e.member)
            x["count"] += 1
            x["last"] = max(x["last"], e.date)
    # ...but only while it is still being paid: nothing in the last 45 days means it was cancelled
    extra = {k: x for k, x in extra.items() if (x["cover"] - x["last"]).days <= 45}
    for name, x in sorted(extra.items(), key=lambda kv: -kv[1]["weekly"]):
        fixed.append(dict(id=None, item=name, kind="bill", who=" and ".join(sorted(x["who"])), weekly=round(x["weekly"], 2), basis="Average, not on the bill schedule",
                          note=f"Averaged from {x['count']} payment{'s' if x['count'] != 1 else ''}. Add it under Bills to schedule it", cadence="monthly",
                          monthly_amount=round(x["weekly"] * 52 / 12, 2)))

    var: dict[str, dict] = {}
    for e in since:
        if e.nature in ("one_time", "fixed") or not ctx.weeks(e.account_id):
            continue
        v = var.setdefault(e.category, dict(item=e.category, category_id=e.category_id, key=e.category_key, by_account=defaultdict(float),
                                            stores=defaultdict(float)))
        x = float(e.out) / ctx.weeks(e.account_id)
        v["by_account"][e.member] += x
        v["stores"][e.subcategory] += x
    variable = []
    for v in var.values():
        weekly = sum(v["by_account"].values())
        variable.append(dict(item=v["item"], category_id=v["category_id"], key=v["key"], weekly=round(weekly, 2),
                             by_account={k: round(x, 2) for k, x in v["by_account"].items()},
                             stores=sorted(([k, round(x, 2)] for k, x in v["stores"].items()), key=lambda s: -s[1])))
    variable.sort(key=lambda x: -x["weekly"])

    incomes = db.execute(select(IncomeSource).where(IncomeSource.is_active).options(joinedload(IncomeSource.member))).scalars().all()
    income = [dict(id=i.id, item=i.name, who=i.member.display_name if i.member else "", weekly=round(_weekly(i), 2), cadence=i.cadence,
                   amount=f2(i.amount), weekday=i.weekday) for i in incomes]
    ft, vt = sum(x["weekly"] for x in fixed), sum(x["weekly"] for x in variable)
    shopping = sum(x["weekly"] for x in variable if x["key"] == "shopping")
    inc = sum(x["weekly"] for x in income)
    return dict(
        average_from=ctx.average_from,
        coverage=[dict(member=a.member.display_name, covered_to=a.covered_to, weeks=round(ctx.weeks(a.id), 1)) for a in ctx.accounts],
        income=income, fixed=fixed, variable=variable,
        totals=dict(income=round(inc, 2), fixed=round(ft, 2), variable=round(vt, 2), living=round(ft + vt, 2), left=round(inc - ft - vt, 2),
                    variable_no_shopping=round(vt - shopping, 2), living_no_shopping=round(ft + vt - shopping, 2), left_no_shopping=round(inc - ft - vt + shopping, 2)),
    )


def _weekly(i: IncomeSource) -> float:
    amount = float(i.amount)
    return {"weekly": amount, "fortnightly": amount / 2, "monthly": amount * 12 / 52}.get(i.cadence, amount)


# ------------------------------------------------------------------ bills and projections


def _month_add(y: int, m: int, k: int) -> tuple[int, int]:
    m += k
    return y + (m - 1) // 12, (m - 1) % 12 + 1


def _month_end(y: int, m: int) -> dt.date:
    return dt.date(y, m, calendar.monthrange(y, m)[1])


def bills(db: Session, ctx: Context, entries: list[Entry], rr: dict | None = None) -> dict:
    rr = rr or run_rate(db, ctx, entries)
    monthly_amount = {f["id"]: f["monthly_amount"] for f in rr["fixed"] if f["id"]}
    all_bills = db.execute(select(RecurringBill).options(joinedload(RecurringBill.merchant), joinedload(RecurringBill.member)).order_by(RecurringBill.id)).scalars().all()
    active = [b for b in all_bills if b.is_active]
    today = ctx.max_date
    y0, m0 = today.year, today.month
    proj_months = [_month_add(y0, m0, i) for i in range(1, ctx.projection_months + 1)]
    horizon = _month_end(*proj_months[-1]) if proj_months else today
    account_of_member = {}
    for a in ctx.accounts:
        account_of_member.setdefault(a.member_id, a.id)
    paid = [e for e in entries if e.flow == "expense" and e.source != "receipt"]

    def schedule(b: RecurringBill, start: dt.date, end: dt.date) -> list[dt.date]:
        out = []
        if b.cadence == "every_n_days" and b.anchor_date and b.every_days:
            d = b.anchor_date
            while d > start:
                d -= dt.timedelta(days=b.every_days)
            while d <= end:
                if d >= start:
                    out.append(d)
                d += dt.timedelta(days=b.every_days)
        elif b.cadence == "quarterly" and b.anchor_date:
            y, m = b.anchor_date.year, b.anchor_date.month
            while (y, m) > (start.year, start.month):
                y, m = _month_add(y, m, -3)
            while dt.date(y, m, 1) <= end:
                d = dt.date(y, m, min(b.anchor_date.day, 28))
                if start <= d <= end:
                    out.append(d)
                y, m = _month_add(y, m, 3)
        elif b.cadence == "monthly":
            y, m = start.year, start.month
            while dt.date(y, m, 1) <= end:
                d = dt.date(y, m, min(b.day_of_month or 1, 28))
                if start <= d <= end:
                    out.append(d)
                y, m = _month_add(y, m, 1)
        return out

    def amount_of(b: RecurringBill) -> float:
        return float(b.amount) if b.amount is not None else float(monthly_amount.get(b.id) or 0)

    upcoming, quarterly_due = [], []
    for b in active:
        for d in schedule(b, today + dt.timedelta(days=1), horizon):
            est = b.amount is None or b.cadence == "quarterly"
            upcoming.append(dict(due=d, bill_id=b.id, item=b.name, who=b.member.display_name if b.member else "", amount=round(amount_of(b), 2), estimated=est,
                                 note={"every_n_days": f"Every {b.every_days} days", "quarterly": "Quarterly", "monthly": f"Monthly, around day {b.day_of_month}"}[b.cadence]))
            if b.cadence == "quarterly":
                quarterly_due.append((d, amount_of(b)))
    upcoming.sort(key=lambda u: (u["due"], u["item"]))

    # a bill is missed when its usual date has passed inside the statement coverage and no payment showed up near it
    missed = []
    for b in active:
        acct = account_of_member.get(b.member_id)
        covered = ctx.cover.get(acct)
        if not covered or not b.merchant_id:
            continue
        mine = [e for e in paid if e.merchant_id == b.merchant_id and e.account_id == acct and (b.kind == "rent" or e.nature == "fixed")]
        if not mine:
            continue
        first = min(e.date for e in mine)
        # how far from its usual date a payment may land and still count (bill dates drift by a few days)
        grace = {"every_n_days": 4, "monthly": 12, "quarterly": 30}[b.cadence]
        for d in schedule(b, first, covered - dt.timedelta(days=grace)):
            hit = any(abs((e.date - d).days) <= grace for e in mine)
            if not hit:
                missed.append(dict(expected=d, bill_id=b.id, item=b.name, who=b.member.display_name if b.member else "", amount=round(amount_of(b), 2),
                                   note=f"No payment to {b.merchant.name} found in {d:%B %Y}" if b.cadence == "monthly" else f"No payment to {b.merchant.name} found near {d:%-d %b %Y}"))

    # month by month: pay in, scheduled bills and average variable spending out
    incomes = db.execute(select(IncomeSource).where(IncomeSource.is_active)).scalars().all()
    balance = sum(a["balance"] for a in balances(db, ctx))
    vt = rr["totals"]["variable"]
    monthly_bills = sum(amount_of(b) for b in active if b.cadence == "monthly")
    extra_fixed_weekly = sum(f["weekly"] for f in rr["fixed"] if f["id"] is None)
    projections, bal = [], balance
    for (y, m) in proj_months:
        st, en = dt.date(y, m, 1), _month_end(y, m)
        nd = (en - st).days + 1
        days = [st + dt.timedelta(days=i) for i in range(nd)]
        pay, paydays = 0.0, 0
        for i in incomes:
            if i.cadence == "weekly":
                n = sum(1 for d in days if d.weekday() == (i.weekday if i.weekday is not None else 0))
            elif i.cadence == "fortnightly":
                n = round(nd / 14)
            else:
                n = 1
            pay += n * float(i.amount)
            paydays += n
        rent_n = sum(len(schedule(b, st, en)) for b in active if b.cadence == "every_n_days")
        rent = sum(len(schedule(b, st, en)) * amount_of(b) for b in active if b.cadence == "every_n_days")
        bill_total = monthly_bills + sum(a for d, a in quarterly_due if st <= d <= en) + extra_fixed_weekly * nd / 7
        variable = vt * nd / 7
        total = rent + bill_total + variable
        net = pay - total
        bal += net
        projections.append(dict(month=f"{y}-{m:02d}", paydays=paydays, income=round(pay, 2), rent_payments=rent_n, rent=round(rent, 2), bills=round(bill_total, 2),
                                variable=round(variable, 2), total_expenses=round(total, 2), net=round(net, 2), projected_balance=round(bal, 2)))

    return dict(
        as_of=today, balance=round(balance, 2), upcoming=upcoming, missed=missed, projections=projections,
        bills=[dict(id=b.id, name=b.name, kind=b.kind, merchant_id=b.merchant_id, merchant=b.merchant.name if b.merchant else None,
                    member_id=b.member_id, who=b.member.display_name if b.member else "", cadence=b.cadence, amount=f2(b.amount) if b.amount is not None else None,
                    estimated_amount=round(amount_of(b), 2), every_days=b.every_days, anchor_date=b.anchor_date, day_of_month=b.day_of_month,
                    note=b.note, is_active=b.is_active) for b in all_bills],
    )


# ------------------------------------------------------------------ savings and one-time costs


def savings(entries: list[Entry]) -> dict:
    rows, run = [], ZERO
    people: dict[str, dict] = {}
    for e in entries:
        if e.flow not in ("savings_in", "savings_out"):
            continue
        run += e.amount
        rows.append(dict(id=e.id, txn_id=e.txn_id, date=e.date, account=e.member, person=e.merchant, direction="Received" if e.amount > 0 else "Sent back",
                         description=e.description, amount=f2(e.amount), running_net=f2(run)))
        p = people.setdefault(e.merchant, dict(person=e.merchant, received=ZERO, sent=ZERO, count=0))
        p["count"] += 1
        if e.amount > 0:
            p["received"] += e.amount
        else:
            p["sent"] += e.out
    received, sent = S(p["received"] for p in people.values()), S(p["sent"] for p in people.values())
    return dict(received=f2(received), sent=f2(sent), net=f2(received - sent), transfers=rows,
                people=[{**p, "received": f2(p["received"]), "sent": f2(p["sent"]), "net": f2(p["received"] - p["sent"])} for p in people.values()])


def one_time(entries: list[Entry]) -> dict:
    exp = [e for e in entries if e.flow == "expense" and e.nature == "one_time"]
    groups: dict[str, dict] = {}
    for e in exp:
        g = groups.setdefault(e.category, dict(category=e.category, category_id=e.category_id, total=ZERO, items={}))
        g["total"] += e.out
        it = g["items"].setdefault(e.subcategory, dict(item=e.subcategory, total=ZERO, count=0, first=e.date, last=e.date))
        it["total"] += e.out
        it["count"] += 1
        it["last"] = max(it["last"], e.date)
    out = []
    for g in sorted(groups.values(), key=lambda g: -g["total"]):
        out.append(dict(category=g["category"], category_id=g["category_id"], total=f2(g["total"]),
                        items=sorted(({**i, "total": f2(i["total"])} for i in g["items"].values()), key=lambda i: -i["total"])))
    return dict(total=f2(S(e.out for e in exp)), groups=out,
                rows=[dict(id=e.id, txn_id=e.txn_id, date=e.date, account=e.member, merchant=e.merchant, description=e.description, category=e.category,
                           subcategory=e.subcategory, amount=f2(e.out)) for e in sorted(exp, key=lambda e: e.date)])
