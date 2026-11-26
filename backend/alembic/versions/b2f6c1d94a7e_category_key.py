"""category key

Built-in categories get a stable key, so the code no longer finds them by name and a household
can rename them.

Revision ID: b2f6c1d94a7e
Revises: 838bb2fc6cde
Create Date: 2026-11-27 01:30:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b2f6c1d94a7e'
down_revision: Union[str, Sequence[str], None] = '838bb2fc6cde'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# The names built-in categories were created with before they had keys.
FIRST_NAMES = {
    "Salary": "salary", "Refunds": "refunds", "Other income": "other_income", "Savings from India": "savings_in",
    "Savings sent back": "savings_out", "Internal transfer": "transfer", "Rent": "rent", "Household": "groceries",
    "Bills & utilities": "bills", "Shopping": "shopping", "Petrol": "petrol", "Transport": "transport",
    "Dining & takeaway": "dining", "Health": "health", "Personal care": "personal_care", "School & kids": "school",
    "Donations": "donations", "Uncategorised": "uncategorised",
}


def upgrade() -> None:
    op.add_column('category', sa.Column('key', sa.String(length=40), nullable=True))
    op.create_unique_constraint('category_key_key', 'category', ['key'])
    set_key = sa.text("update category set key = :key where name = :name and is_system")
    for name, key in FIRST_NAMES.items():
        op.execute(set_key.bindparams(key=key, name=name))
    # anything else was a household's own category: it keeps its rows and becomes editable like one added in the app
    op.execute("update category set is_system = false where key is null")


def downgrade() -> None:
    op.execute("update category set is_system = true where key is not null")
    op.drop_constraint('category_key_key', 'category', type_='unique')
    op.drop_column('category', 'key')
