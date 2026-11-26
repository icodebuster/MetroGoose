"""The AI categoriser, with the Anthropic client replaced by a stand-in. No network, no key, no cost."""
import json
from types import SimpleNamespace

import anthropic
import pytest
from sqlalchemy import select

from app.config import get_settings
from app.models import BankTransaction, Category, Product
from app.services import ai, importer


class FakeClient:
    """Records the request and answers with whatever `reply` builds from it."""

    calls: list[dict] = []
    reply = None
    error = None

    def __init__(self, **kw):
        self.messages = SimpleNamespace(create=self._create)
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        FakeClient.calls.append(kw)
        if FakeClient.error:
            raise FakeClient.error
        return SimpleNamespace(stop_reason="end_turn", usage=SimpleNamespace(input_tokens=10, output_tokens=5),
                               content=[SimpleNamespace(type="text", text=json.dumps({"results": FakeClient.reply(kw)}))])


@pytest.fixture()
def fake_ai(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    get_settings.cache_clear()
    monkeypatch.setattr(anthropic, "Anthropic", FakeClient)
    FakeClient.calls, FakeClient.reply, FakeClient.error = [], None, None
    yield FakeClient
    get_settings.cache_clear()


def sent_items(call):
    return json.loads(call["messages"][0]["content"].split("\n", 1)[1])


def test_off_without_a_key(loaded):
    get_settings.cache_clear()
    out = ai.categorise_transactions([{"id": 1, "description": "X", "direction": "money out"}], [{"name": "Shopping", "kind": "expense", "description": ""}])
    assert not out.ok and "ANTHROPIC_API_KEY" in out.error and out.results == []


def test_transaction_suggestion_is_applied_and_flagged(db, fake_ai):
    t = db.execute(select(BankTransaction).where(BankTransaction.description.ilike("%KFC%"))).scalars().first()
    original = (t.category_id, t.categorised_by, t.review_status, t.merchant_id, t.subcategory)
    fake_ai.reply = lambda kw: [dict(id=t.id, merchant="KFC", keyword="KFC TESTVILLE", category="Dining & takeaway", subcategory="KFC", nature="variable",
                                     frequency="Ad hoc", confidence=0.93, reason="Fast food chain.")]
    out = importer.categorise_transactions(db, [t])
    assert out.ok
    call = fake_ai.calls[0]
    # only the description and the direction leave the machine: no amount, balance or account
    assert sent_items(call) == [{"id": t.id, "description": t.description, "direction": "money out"}]
    schema = call["output_config"]["format"]["schema"]
    assert call["output_config"]["effort"] == "low" and call["output_config"]["format"]["type"] == "json_schema"
    assert "Dining & takeaway" in schema["properties"]["results"]["items"]["properties"]["category"]["enum"]
    assert "Savings from overseas" not in schema["properties"]["results"]["items"]["properties"]["category"]["enum"]  # set by household rules only
    assert "Australian household (Testville, New South Wales)" in call["system"] and "choose Uncategorised with low confidence" in call["system"]
    assert call["model"] == get_settings().anthropic_model and call.get("fallbacks") == "default"
    assert t.category.name == "Dining & takeaway" and t.categorised_by == "ai" and t.review_status == "needs_review"
    assert t.ai_confidence == 0.93 and t.ai_keyword == "KFC TESTVILLE"
    db.rollback()
    assert (t.category_id, t.categorised_by, t.review_status, t.merchant_id, t.subcategory) == original


def test_wrong_direction_and_invented_keyword_are_ignored(db, fake_ai):
    t = db.execute(select(BankTransaction).where(BankTransaction.description.ilike("%KFC%"))).scalars().first()
    before = t.category_id
    fake_ai.reply = lambda kw: [dict(id=t.id, merchant="KFC", keyword="X", category="Salary", subcategory="", nature="variable", frequency="Ad hoc", confidence=1, reason="")]
    importer.categorise_transactions(db, [t])
    assert t.category_id == before  # an income category on money out is not applied
    fake_ai.reply = lambda kw: [dict(id=t.id, merchant="KFC", keyword="NOT IN THE TEXT", category="Dining & takeaway", subcategory="KFC", nature="variable",
                                     frequency="Ad hoc", confidence=0.9, reason="")]
    importer.categorise_transactions(db, [t])
    assert t.ai_keyword is None  # a keyword that is not in the description can never become a rule
    db.rollback()


def test_product_suggestion(db, fake_ai):
    p = db.execute(select(Product).where(Product.receipt_name == "STRAWBERRIES")).scalars().first()
    fake_ai.reply = lambda kw: [dict(id=p.id, standard_name="Strawberries", brand=None, category="fruit", confidence=0.99)]
    out = importer.categorise_products(db, [p])
    assert out.ok and sent_items(fake_ai.calls[0]) == [{"id": p.id, "receipt_name": "STRAWBERRIES", "size": p.size_text or None}]
    assert "fruit" in fake_ai.calls[0]["output_config"]["format"]["schema"]["properties"]["results"]["items"]["properties"]["category"]["enum"]
    assert p.categorised_by == "ai" and p.review_status == "needs_review" and p.category.key == "fruit"
    db.rollback()


def test_api_failure_never_breaks_an_import(db, fake_ai):
    t = db.execute(select(BankTransaction).where(BankTransaction.description.ilike("%KFC%"))).scalars().first()
    before = (t.category_id, t.categorised_by)
    fake_ai.error = anthropic.APIConnectionError(request=None)
    out = importer.categorise_transactions(db, [t])
    assert not out.ok and "reach" in out.error and (t.category_id, t.categorised_by) == before
    db.rollback()


def test_large_batches_are_chunked(fake_ai):
    fake_ai.reply = lambda kw: [dict(id=i["id"], merchant="M", keyword="K", category="Shopping", subcategory="M", nature="variable", frequency="Ad hoc",
                                     confidence=0.5, reason="") for i in sent_items(kw)]
    items = [dict(id=n, description=f"SHOP {n}", direction="money out") for n in range(ai.CHUNK + 5)]
    out = ai.categorise_transactions(items, [dict(name="Shopping", kind="expense", description="")])
    assert len(fake_ai.calls) == 2 and len(out.results) == ai.CHUNK + 5
