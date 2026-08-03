"""Add per-company tax rate, and make each charge row self-explanatory

Revision ID: 0004
Revises: 0003
Create Date: 2026-08-02

Changes:
  - New column: companies.tax_rate (float, default 1.0)
      Multiplier applied to the market-wide operating cost. Every company starts
      at 1.0 — everyone pays the same — and events may later move one company
      without touching the others. Stored as a rate rather than an amount so the
      global setting keeps steering the whole market while relative gaps hold.
  - New columns: company_charges.base_amount / company_charges.tax_rate
      A charge row now carries amount = base_amount x tax_rate, so one can tell
      afterwards WHY two companies paid different sums.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "companies",
        sa.Column("tax_rate", sa.Float, nullable=False, server_default="1.0"),
    )
    op.add_column(
        "company_charges",
        sa.Column("base_amount", sa.Float, nullable=False, server_default="0.0"),
    )
    op.add_column(
        "company_charges",
        sa.Column("tax_rate", sa.Float, nullable=False, server_default="1.0"),
    )


def downgrade() -> None:
    op.drop_column("company_charges", "tax_rate")
    op.drop_column("company_charges", "base_amount")
    op.drop_column("companies", "tax_rate")
