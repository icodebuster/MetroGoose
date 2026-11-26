"""Tests run against their own database (metrogoose_test) with made-up data, never the real one.

The files are numbered because they share one loaded database: 2_ledger checks the state straight
after import, 3_api then changes it through the endpoints.
"""
import os
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.config import get_settings

_real = make_url(get_settings().database_url)
TEST_URL = _real.set(database=(_real.database or "metrogoose") + "_test")
with create_engine(_real.set(database="postgres"), isolation_level="AUTOCOMMIT").connect() as conn:
    if not conn.execute(text("select 1 from pg_database where datname = :n"), {"n": TEST_URL.database}).scalar():
        conn.execute(text(f'create database "{TEST_URL.database}"'))

os.environ["DATABASE_URL"] = TEST_URL.render_as_string(hide_password=False)
os.environ["ANTHROPIC_API_KEY"] = ""  # tests never call the AI
os.environ["SEED_USERS"] = "tester@example.com:Tester:Alex"
os.environ["HOUSEHOLD_FILE"] = str(Path(__file__).parent / "household.json")  # a made-up household: Alex and Sam
os.environ["SEED_PASSWORD"] = "correct-horse-battery"
get_settings.cache_clear()

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.seed.reference import seed  # noqa: E402
from app.services import importer  # noqa: E402

from . import samples  # noqa: E402


@pytest.fixture(scope="session")
def loaded():
    """A fresh database with the starting data, the made-up household, two statements and one receipt."""
    assert engine.url.database.endswith("_test")
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
        results = {}
        for name, text_, fn in (("alex", samples.STATEMENT_ALEX, importer._import_statement),
                                ("sam", samples.STATEMENT_SAM, importer._import_statement),
                                ("receipt", samples.RECEIPT, importer._import_receipt)):
            res = importer.ImportResult(file_name=f"{name}.pdf")
            doc, rows = fn(db, res, text_, False)
            doc.file_name, doc.file_sha256, doc.status = res.file_name, name.ljust(64, "0"), "imported"
            db.add(doc)
            db.flush()
            for r in rows:
                r.document_id = doc.id
            results[name] = res
        from app.services import matching
        results["linked"] = matching.link_receipts(db)
        db.commit()
    return results


@pytest.fixture()
def db(loaded):
    with SessionLocal() as session:
        yield session


@pytest.fixture(scope="session")
def client(loaded):
    c = TestClient(app)
    r = c.post("/api/auth/login", json={"email": "tester@example.com", "password": "correct-horse-battery"})
    assert r.status_code == 200, r.text
    return c
