from decimal import Decimal

import pytest

from app.parsers import coles, commbank, pdf_text

from . import samples


def test_detects_document_kind():
    assert pdf_text.detect_kind(samples.STATEMENT_ALEX) == "bank_statement"
    assert pdf_text.detect_kind(samples.STATEMENT_SAM) == "bank_statement"
    assert pdf_text.detect_kind(samples.RECEIPT) == "receipt"
    assert pdf_text.detect_kind("Dear customer, your parcel is on its way") == "unknown"


def test_statement_netbank_layout():
    st = commbank.parse(samples.STATEMENT_ALEX)
    assert st.last4 == "1111" and st.bsb == "062000" and st.holder_name == "TEST PERSON"
    assert str(st.period_from) == "2026-09-01" and str(st.period_to) == "2026-09-30"
    assert len(st.rows) == 9
    assert st.opening_balance == 0 and st.closing_balance == Decimal("5023.94")
    assert commbank.balance_breaks(st.rows) == []
    amazon = st.rows[3]
    assert amazon.amount == Decimal("-481.86") and str(amazon.value_date) == "2026-09-03"
    assert "Card xx" not in amazon.description and "Value Date" not in amazon.description
    assert st.rows[0].description.endswith("Personal Loan Returned")  # the reference line is kept
    assert "Home Expense" in st.rows[6].description


def test_statement_app_layout_is_reordered_oldest_first():
    st = commbank.parse(samples.STATEMENT_SAM)
    assert st.last4 == "2222"
    assert [str(r.date) for r in st.rows] == ["2026-09-12", "2026-09-16", "2026-09-18"]
    assert st.rows[1].amount == Decimal("-23.50")
    assert commbank.balance_breaks(st.rows) == []


def test_a_misread_amount_breaks_the_balance_chain():
    st = commbank.parse(samples.STATEMENT_ALEX.replace("-$30.00", "-$33.00"))
    breaks = commbank.balance_breaks(st.rows)
    assert [b.description for b in breaks] == ["LEBARA RECHARGE"]


def test_receipt_adds_up_and_shares_the_deal():
    rc = coles.parse(samples.RECEIPT)
    assert rc.store_number == "1234" and rc.invoice_number == "10000001234002900000"
    assert rc.purchased_at.isoformat() == "2026-09-14T12:16:00+10:00"
    assert rc.item_count == 6 and rc.total_amount == Decimal("23.50") and rc.amount_paid == Decimal("23.50")
    assert [i.desc for i in rc.items] == ["STRAWBERRIES", "COLES FAST FLY SPRAY", "LEBANESE CUCUMBERS", "DRAGONFRUIT GELATO"]
    coles.share_discounts(rc)
    berries, spray, cucumber, _ = rc.items
    assert berries.quantity == 2 and berries.discount_amount == Decimal("2.00") and berries.net_amount == Decimal("7.00")
    assert rc.discounts[0].allocation == "deal_match" and rc.discounts[0].discount_type == "MULTIBUY"
    assert spray.is_gst_applicable and spray.gst_amount == Decimal("0.69")
    assert cucumber.weight_kg == Decimal("1.476") and cucumber.quantity == 1
    assert coles.check(rc) == []


def test_receipt_that_does_not_add_up_is_reported():
    rc = coles.parse(samples.RECEIPT.replace("$23.50", "$25.50"))
    coles.share_discounts(rc)
    assert any("printed total" in p for p in coles.check(rc))


def test_not_a_receipt():
    with pytest.raises(ValueError):
        coles.parse("just some text")
