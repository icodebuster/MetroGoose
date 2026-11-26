"""Command line for setup and bulk work.

    python -m app.cli migrate            create or upgrade the database tables
    python -m app.cli seed               add the starting data, the household file if there is one, and the first users
    python -m app.cli import-folder      import every PDF under data/statements and data/receipts
    python -m app.cli import FILE...     import specific PDFs
    python -m app.cli set-password EMAIL change a user's password
    python -m app.cli categorise         send uncategorised rows and products to the AI
"""
import argparse
import getpass
import sys
from pathlib import Path

from sqlalchemy import select

from .config import get_settings
from .db import SessionLocal
from .models import BankTransaction, Category, Product, User
from .security import hash_password
from .services import importer


def migrate() -> None:
    from alembic import command
    from alembic.config import Config

    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(cfg, "head")
    print("Database is up to date.")


def seed() -> None:
    from .seed.reference import seed as run

    with SessionLocal() as db:
        added = run(db)
    print("Seeded:", ", ".join(f"{v} {k}" for k, v in added.items()) or "nothing new")


def import_files(paths: list[Path], dry_run: bool = False, use_ai: bool = True) -> int:
    failed = 0
    with SessionLocal() as db:
        for p in paths:
            res = importer.import_pdf(db, p.read_bytes(), p.name, dry_run=dry_run, use_ai=use_ai)
            failed += res.status == "rejected"
            print(f"  [{res.status:<9}] {p.name}: {res.message}")
            for w in res.warnings:
                print(f"              note: {w}")
    return failed


def import_folder(dry_run: bool = False, use_ai: bool = True) -> int:
    data = get_settings().data_path
    # statements oldest first, so each one continues from the last; then receipts, which link to them
    statements = sorted((data / "statements").glob("*.pdf"), key=lambda p: (_period_end(p), p.name))
    receipts = sorted((data / "receipts").rglob("*.pdf"))
    print(f"Importing {len(statements)} statement(s) and {len(receipts)} receipt(s) from {data}")
    return import_files(statements + receipts, dry_run, use_ai)


def _period_end(path: Path) -> str:
    from .parsers import commbank, pdf_text

    try:
        st = commbank.parse(pdf_text.extract_text(path.read_bytes()))
        return str(st.period_to or "")
    except Exception:
        return ""


def set_password(email: str) -> None:
    with SessionLocal() as db:
        user = db.execute(select(User).where(User.email == email.lower())).scalar_one_or_none()
        if not user:
            sys.exit(f"No user with email {email}.")
        pw = getpass.getpass("New password: ")
        if len(pw) < 10 or pw != getpass.getpass("Again: "):
            sys.exit("Passwords must match and be at least 10 characters.")
        user.password_hash = hash_password(pw)
        db.commit()
    print("Password changed.")


def categorise() -> None:
    with SessionLocal() as db:
        unc = db.execute(select(Category).where(Category.key == "uncategorised")).scalar_one()
        txns = db.execute(select(BankTransaction).where(BankTransaction.category_id == unc.id)).scalars().all()
        prods = db.execute(select(Product).where(Product.categorised_by == "none")).scalars().all()
        print(f"{len(txns)} uncategorised transaction(s), {len(prods)} uncategorised product(s)")
        for label, outcome in (("transactions", importer.categorise_transactions(db, txns) if txns else None),
                               ("products", importer.categorise_products(db, prods) if prods else None)):
            if outcome is not None:
                print(f"  {label}: {outcome.error or f'{len(outcome.results)} suggestion(s) applied, flagged for review'}")
        db.commit()


def main() -> None:
    ap = argparse.ArgumentParser(prog="python -m app.cli", description="MetroGoose setup and bulk import")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("migrate")
    sub.add_parser("seed")
    for name in ("import-folder", "import"):
        p = sub.add_parser(name)
        p.add_argument("--dry-run", action="store_true", help="show what would happen, change nothing")
        p.add_argument("--no-ai", action="store_true", help="do not call the AI categoriser")
        if name == "import":
            p.add_argument("files", nargs="+", type=Path)
    sub.add_parser("set-password").add_argument("email")
    sub.add_parser("categorise")
    a = ap.parse_args()
    if a.cmd == "migrate":
        migrate()
    elif a.cmd == "seed":
        seed()
    elif a.cmd == "import-folder":
        sys.exit(1 if import_folder(a.dry_run, not a.no_ai) else 0)
    elif a.cmd == "import":
        sys.exit(1 if import_files(a.files, a.dry_run, not a.no_ai) else 0)
    elif a.cmd == "set-password":
        set_password(a.email)
    elif a.cmd == "categorise":
        categorise()


if __name__ == "__main__":
    main()
