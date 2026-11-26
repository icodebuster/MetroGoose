"""A new install with no household file: the starting data alone, added once."""
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db import Base, SessionLocal, engine
from app.main import app
from app.models import BankAccount, Category, Member, RecurringBill, Rule, Store
from app.seed import reference
from app.services.tagging import Tagger


def test_a_fresh_install_starts_generic_and_empty():
    assert engine.url.database.endswith("_test")
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        added = reference.seed(db, household={})
        count = lambda model: db.execute(select(func.count()).select_from(model)).scalar()  # noqa: E731
        assert added["categories"] == len(reference.CATEGORIES) and added["rules"] == len(reference.STARTER_RULES)
        assert count(BankAccount) == 0 and count(RecurringBill) == 0 and count(Store) == 0
        assert [m.display_name for m in db.execute(select(Member)).scalars()] == ["Alex"]   # only the member named in SEED_USERS
        cats = {c.key: c for c in db.execute(select(Category)).scalars()}
        assert cats["groceries"].name == "Groceries" and cats["savings_in"].name == "Savings brought in"
        assert all(c.is_system for c in cats.values())
        assert max(cats.values(), key=lambda c: c.sort_order).key == "uncategorised"
        # the fall-back categories the tagger needs are there, and every starter rule points at a real category
        assert Tagger(db).uncategorised.key == "uncategorised"
        assert count(Rule) == db.execute(select(func.count()).select_from(Rule).join(Rule.category)).scalar()
        assert reference.seed(db, household={}) == {}   # running it again adds nothing


def test_every_page_loads_on_an_empty_household():
    """Straight after the test above: nothing imported, no accounts, no bills."""
    c = TestClient(app)
    assert c.post("/api/auth/login", json={"email": "tester@example.com", "password": "correct-horse-battery"}).status_code == 200
    for path in ("/api/meta", "/api/overview", "/api/income", "/api/expenses", "/api/merchants", "/api/transactions", "/api/planning/run-rate",
                 "/api/planning/bills", "/api/planning/savings", "/api/planning/income-sources", "/api/spending/dataset", "/api/imports", "/api/review",
                 "/api/review/count", "/api/settings/categories", "/api/settings/rules", "/api/settings/household"):
        r = c.get(path)
        assert r.status_code == 200, (path, r.text)
    s = c.get("/api/settings/setup").json()
    assert s == dict(members=1, accounts=0, statements=0, receipts=0, bills=0, income_sources=0, averages_set=False, ai=False)
    overview = c.get("/api/overview").json()
    assert overview["totals"]["money_in"] == 0 and overview["flow"]["links"] == []
