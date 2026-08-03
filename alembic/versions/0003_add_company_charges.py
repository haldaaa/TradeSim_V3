"""Add company_charges table — per-company ledger of money outflows

Revision ID: 0003
Revises: 0002
Create Date: 2026-08-01

Changes:
  - New table: company_charges (company_id, company_name, charge_type, amount,
    tick_number, created_at, run_id)

Design notes:
  - company_id carries NO foreign key, on purpose. Dynamic companies are deleted
    when a run is stopped; this ledger must survive them, exactly like
    transactions.seller_id / buyer_id.
  - company_name is denormalised so a charge stays readable after the company
    is gone.
  - charge_type leaves room for future outflows (taxes, storage, loan interest).
"""

from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel
from alembic import op

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "company_charges",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("company_id", sa.Integer, nullable=False),
        sa.Column("company_name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("charge_type", sqlmodel.sql.sqltypes.AutoString(),
                  nullable=False, server_default="operating_costs"),
        sa.Column("amount", sa.Float, nullable=False),
        sa.Column("tick_number", sa.Integer, nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()")),
        sa.Column("run_id", sa.Integer, sa.ForeignKey("simulation_runs.id"), nullable=True),
    )
    op.create_index("ix_company_charges_company_id", "company_charges", ["company_id"])
    op.create_index("ix_company_charges_charge_type", "company_charges", ["charge_type"])
    op.create_index("ix_company_charges_tick_number", "company_charges", ["tick_number"])
    op.create_index("ix_company_charges_run_id", "company_charges", ["run_id"])


def downgrade() -> None:
    op.drop_index("ix_company_charges_run_id", table_name="company_charges")
    op.drop_index("ix_company_charges_tick_number", table_name="company_charges")
    op.drop_index("ix_company_charges_charge_type", table_name="company_charges")
    op.drop_index("ix_company_charges_company_id", table_name="company_charges")
    op.drop_table("company_charges")
