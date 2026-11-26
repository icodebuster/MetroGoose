"""Coles in-store receipt parser.

parse() reads the printed lines. share_discounts() then spreads each deal line over the items it
belongs to, which needs each item's product category, so the importer calls it after matching
products. check() confirms the receipt adds up before anything is saved.
"""
import datetime as dt
import re
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from itertools import combinations
from zoneinfo import ZoneInfo

CENT = Decimal("0.01")
ZERO = Decimal("0")
ITEM_RE = re.compile(
    r"^(?P<flags>[*% ]{0,2})\s?(?P<desc>\S.*?)"
    r"(?:\s+(?P<size>\d*\.?\d*(?:GRAM|KG|ML|LITRE|EACH|PACK|PAIR|BUNCH|PERKG|SHEET|METRE)))?"
    r"\s{2,}(?P<amt>[\d.]+)$"
)
UNITS = {"GRAM": "g", "KG": "kg", "ML": "ml", "LITRE": "L", "EACH": "each", "PACK": "pack", "BUNCH": "bunch",
         "PAIR": "pair", "SHEET": "sheets", "METRE": "m"}
DEAL_RE = re.compile(r"(\d+)\s*F(?:OR)?\s*\$\s*(\d+(?:\.\d+)?)")


def r2(x) -> Decimal:
    return Decimal(x).quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass
class ReceiptItem:
    line_no: int
    desc: str
    size: str | None
    gross_amount: Decimal
    quantity: int = 1
    unit_price: Decimal | None = None
    weight_kg: Decimal | None = None
    price_per_kg: Decimal | None = None
    is_on_special: bool = False
    is_gst_applicable: bool = False
    # filled by share_discounts()
    discount_amount: Decimal = ZERO
    discount_pct: Decimal | None = None
    deal_text: str | None = None
    net_amount: Decimal = ZERO
    gst_amount: Decimal = ZERO
    # set by the importer before share_discounts(): the product's category name
    category_name: str = "Other"

    @property
    def receipt_text(self) -> str:
        return self.desc + (" " + self.size if self.size else "")

    @property
    def units(self) -> int:
        return self.quantity if self.weight_kg is None else 1


@dataclass
class ReceiptDiscount:
    line_no: int
    description: str
    amount: Decimal
    items_before: int  # how many item lines were printed above it
    discount_type: str = "OFFER"
    deal_quantity: int | None = None
    deal_price: Decimal | None = None
    allocation: str = "line_above"
    item_line_nos: list[int] = field(default_factory=list)


@dataclass
class Receipt:
    store_number: str
    store_name_printed: str
    phone: str | None
    invoice_number: str | None
    register_no: str
    receipt_no: str
    purchased_at: dt.datetime
    item_count: int
    total_amount: Decimal
    gst_amount: Decimal
    total_savings: Decimal | None
    flybuys_redeemed: Decimal
    payment_method: str
    items: list[ReceiptItem]
    discounts: list[ReceiptDiscount]

    @property
    def purchase_date(self) -> dt.date:
        return self.purchased_at.date()

    @property
    def subtotal_amount(self) -> Decimal:
        return sum((i.gross_amount for i in self.items), ZERO)

    @property
    def discount_amount(self) -> Decimal:
        return sum((d.amount for d in self.discounts), ZERO)

    @property
    def amount_paid(self) -> Decimal:
        return self.total_amount - self.flybuys_redeemed


def phone_fmt(p: str | None) -> str | None:
    if not p:
        return None
    digits = re.sub(r"\D", "", p)
    return f"{digits[:2]} {digits[2:6]} {digits[6:]}" if len(digits) == 10 else p.strip()


def size_parts(size: str | None):
    """(value, unit, sold_by_weight) from a printed size such as 200GRAM or PERKG."""
    if not size:
        return None, None, False
    if size == "PERKG":
        return None, "kg", True
    m = re.match(r"(\d*\.?\d*)([A-Z]+)$", size)
    return (Decimal(m[1]) if m[1] else None), UNITS[m[2]], False


def parse(text: str, tz: str = "Australia/Sydney") -> Receipt:
    lines = text.split("\n")

    def g(pattern, flags=0):
        m = re.search(pattern, text, flags)
        return m.group(1) if m else None

    store = re.search(r"Store:\s*(\d+) - (.+)", text)
    when = re.search(r"Date:\s*(\S+)\s+Time:\s*(\S+)", text)
    reg = re.search(r"Register:\s*(\d+)\s+Receipt:\s*(\d+)", text)
    tot = re.search(r"Total for (\d+) items?:\s*\$([\d.]+)", text)
    if not (store and when and reg and tot):
        raise ValueError("This does not look like a Coles in-store receipt (store, date, register or total line missing).")
    dd, mm, yyyy = when.group(1).split("/")
    hh, mi = when.group(2).split(":")[:2]
    purchased_at = dt.datetime(int(yyyy), int(mm), int(dd), int(hh), int(mi), tzinfo=ZoneInfo(tz))
    tenders = re.findall(r"^(EFT|Flybuys value redeemed|CASH)\s+\$([\d.]+)", text, re.M)
    flybuys = sum((Decimal(a) for k, a in tenders if k.startswith("Flybuys")), ZERO)

    start = next(i for i, l in enumerate(lines) if l.strip().startswith("Description"))
    end = next(i for i, l in enumerate(lines) if "Total for" in l)
    line_no = 0
    items: list[ReceiptItem] = []
    discounts: list[ReceiptDiscount] = []
    for l in lines[start + 1:end]:
        if not l.strip():
            continue
        qm = re.match(r"^\s+(\d+) @ \$([\d.]+) EACH$", l)
        wm = re.match(r"^\s+([\d.]+) kg NET @ \$([\d.]+)/kg$", l)
        dm = re.match(r"^\s*(\S.*?)\s{2,}-\$([\d.]+)$", l)
        if qm and items:
            items[-1].quantity, items[-1].unit_price = int(qm[1]), Decimal(qm[2])
            continue
        if wm and items:
            items[-1].weight_kg, items[-1].price_per_kg, items[-1].unit_price = Decimal(wm[1]), Decimal(wm[2]), None
            continue
        line_no += 1
        if dm:
            discounts.append(ReceiptDiscount(line_no=line_no, description=dm[1].strip(), amount=Decimal(dm[2]), items_before=len(items)))
            continue
        im = ITEM_RE.match(l)
        if not im:
            raise ValueError(f"Could not read receipt line: {l.strip()!r}")
        gross = Decimal(im["amt"])
        items.append(ReceiptItem(
            line_no=line_no, desc=im["desc"].strip(), size=im["size"], gross_amount=gross, unit_price=gross,
            is_on_special="*" in im["flags"], is_gst_applicable="%" in im["flags"],
        ))

    savings = g(r"Total Savings\s+\$([\d.]+)")
    return Receipt(
        store_number=store.group(1), store_name_printed=store.group(2).strip(), phone=phone_fmt(g(r"Phone:\s*(.+)")),
        invoice_number=g(r"^\s+(\d{20})\s*$", re.M), register_no=reg.group(1), receipt_no=reg.group(2),
        purchased_at=purchased_at, item_count=int(tot.group(1)), total_amount=Decimal(tot.group(2)),
        gst_amount=Decimal(g(r"GST INCLUDED IN TOTAL\s+\$([\d.]+)") or "0"),
        total_savings=Decimal(savings) if savings else None, flybuys_redeemed=flybuys,
        payment_method="Card" if any(k == "EFT" for k, _ in tenders) else "Cash",
        items=items, discounts=discounts,
    )


def _allocate(desc: str, amount: Decimal, before: list[ReceiptItem]):
    """Pick the item lines a discount belongs to. Returns (lines, method, deal_qty, deal_price)."""
    m = DEAL_RE.search(desc)
    above = before[-1]
    if m:
        n, price = int(m[1]), Decimal(m[2])
        # Only lines from the same category as the item just above can be part of the deal.
        same = [i for i in before[-15:] if i.category_name == above.category_name]
        last = len(same) - 1
        nearest_first = list(range(last - 1, -1, -1))
        # First look for whole deals (units a multiple of n), then for one item at its share of the deal price.
        for whole in (True, False):
            for k in range(0, 5):
                for combo in combinations(nearest_first, k):
                    sel = [same[last]] + [same[i] for i in combo]
                    units = sum(i.units for i in sel)
                    if whole and units % n:
                        continue
                    gross = sum(i.gross_amount for i in sel)
                    if abs(gross - amount - price * units / n) < Decimal("0.005"):
                        return sel, "deal_match", n, price
        return [above], "line_above", n, price
    return [above], "line_above", None, None


def share_discounts(receipt: Receipt) -> None:
    """Spread every discount over its item lines, then work out net amounts and GST per line."""
    for it in receipt.items:
        it.discount_amount, it.deal_text, it.discount_pct = ZERO, None, None
    for d in receipt.discounts:
        before = receipt.items[:d.items_before]
        if not before:
            raise ValueError(f"Discount {d.description!r} is printed before any item.")
        sel, method, n, price = _allocate(d.description, d.amount, before)
        gross_sum = sum(i.gross_amount for i in sel)
        remaining = d.amount
        ordered = sorted(sel, key=lambda i: i.line_no)
        for idx, it in enumerate(ordered):
            share = remaining if idx == len(ordered) - 1 else r2(d.amount * it.gross_amount / gross_sum)
            remaining -= share
            it.discount_amount += share
            it.deal_text = d.description if not it.deal_text else it.deal_text + "; " + d.description
        d.discount_type = "MULTIBUY" if n else "OFFER"
        d.deal_quantity, d.deal_price, d.allocation = n, price, method
        d.item_line_nos = [i.line_no for i in ordered]
    for it in receipt.items:
        it.net_amount = it.gross_amount - it.discount_amount
        if it.discount_amount:
            it.discount_pct = (it.discount_amount / it.gross_amount * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        it.gst_amount = r2(it.net_amount / 11) if it.is_gst_applicable else ZERO


def check(receipt: Receipt) -> list[str]:
    """Reasons the receipt does not add up. Empty means it is safe to save."""
    problems = []
    nets = sum((i.net_amount for i in receipt.items), ZERO)
    if nets != receipt.total_amount:
        problems.append(f"Item lines add up to ${nets} but the printed total is ${receipt.total_amount}.")
    if receipt.subtotal_amount - receipt.discount_amount != receipt.total_amount:
        problems.append("Items minus discounts does not equal the printed total.")
    units = sum(i.quantity for i in receipt.items)
    if units != receipt.item_count:
        problems.append(f"Counted {units} items but the receipt says {receipt.item_count}.")
    for i in receipt.items:
        if i.weight_kg is None and i.unit_price is not None and i.unit_price * i.quantity != i.gross_amount:
            problems.append(f"Quantity times price does not match on {i.receipt_text}.")
    return problems
