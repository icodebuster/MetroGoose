"""CommBank transaction listing parser.

Reads both layouts CommBank produces: the NetBank statement (oldest first, '-$25.00') and the
app's transaction export (newest first, '$-25.00'). Rows come back oldest first with the running
balance checked, so a misread amount cannot slip through.
"""
import datetime as dt
import re
from dataclasses import dataclass, field
from decimal import Decimal

MONEY = r"(-?\$-?[\d,]+\.\d{2})"
LINE = re.compile(r"^\s*(\d{2} [A-Za-z]{3} \d{4})\s+(.*?)\s+" + MONEY + r"\s+" + MONEY + r"\s*$")
NOISE = re.compile(
    r"^(Card xx|Value Date|Account Number|Page\s|Created|While this|we.re not|Transaction Summary|Date\s+Transaction)",
    re.I,
)
VALUE_DATE = re.compile(r"Value Date:\s*(\d{2}/\d{2}/\d{4})")


@dataclass
class StatementRow:
    date: dt.date
    description: str
    amount: Decimal
    balance: Decimal
    value_date: dt.date | None = None


@dataclass
class Statement:
    last4: str
    bsb: str | None
    holder_name: str | None
    account_type: str | None
    period_from: dt.date | None
    period_to: dt.date | None
    rows: list[StatementRow] = field(default_factory=list)

    @property
    def opening_balance(self) -> Decimal | None:
        return (self.rows[0].balance - self.rows[0].amount) if self.rows else None

    @property
    def closing_balance(self) -> Decimal | None:
        return self.rows[-1].balance if self.rows else None


def money(s: str) -> Decimal:
    s = s.replace("$", "").replace(",", "")
    neg = s.count("-") % 2 == 1
    value = Decimal(s.replace("-", ""))
    return -value if neg else value


def _field(text: str, label: str) -> str | None:
    m = re.search(rf"^\s*{label}\s{{2,}}(.+?)\s*$", text, re.M)
    return m.group(1).strip() if m else None


def parse(text: str) -> Statement:
    acct = re.search(r"Account [Nn]umber\s+([\d\- ]{8,})", text)
    digits = re.sub(r"\D", "", acct.group(1)) if acct else ""
    period = re.search(r"from (\d{2}/\d{2}/\d{2})\s*-\s*(\d{2}/\d{2}/\d{2})", text)
    d8 = lambda s: dt.datetime.strptime(s, "%d/%m/%y").date()  # noqa: E731
    bsb = _field(text, "BSB")

    rows: list[StatementRow] = []
    last: StatementRow | None = None
    for line in text.split("\n"):
        m = LINE.match(line)
        if m:
            last = StatementRow(
                date=dt.datetime.strptime(m.group(1), "%d %b %Y").date(),
                description=re.sub(r"\s+", " ", m.group(2)).strip(),
                amount=money(m.group(3)),
                balance=money(m.group(4)),
            )
            rows.append(last)
            continue
        s = line.strip()
        indent = len(line) - len(line.lstrip())
        vd = VALUE_DATE.search(s)
        if last and vd:
            last.value_date = dt.datetime.strptime(vd.group(1), "%d/%m/%Y").date()
        # continuation lines carry the payee's reference ("Personal Loan Returned", "Home Expense")
        if last and s and indent >= 10 and not NOISE.match(s) and len(s) < 60:
            extra = re.sub(r"\s+", " ", s)
            if extra not in last.description:
                last.description += " " + extra
        if s.startswith("Any pending") or s.startswith("Created"):
            last = None
    if rows and rows[0].date > rows[-1].date:
        rows.reverse()  # the app export lists newest first

    return Statement(
        last4=digits[-4:],
        bsb=re.sub(r"\D", "", bsb) if bsb else None,
        holder_name=_field(text, "Account name"),
        account_type=_field(text, "Account type"),
        period_from=d8(period.group(1)) if period else (rows[0].date if rows else None),
        period_to=d8(period.group(2)) if period else (rows[-1].date if rows else None),
        rows=rows,
    )


def balance_breaks(rows: list[StatementRow]) -> list[StatementRow]:
    """Rows where previous balance + amount does not equal the printed balance."""
    return [cur for prev, cur in zip(rows, rows[1:]) if prev.balance + cur.amount != cur.balance]
