"""Add simulation_runs table, run_id FKs, is_seed flags, drop unique on tick_logs

Revision ID: 0002
Revises: 0001
Create Date: 2026-04-13

Changes:
  - New table: simulation_runs (id, started_at, stopped_at, tick_count)
  - New column: transactions.run_id  → FK simulation_runs.id
  - New column: events.run_id        → FK simulation_runs.id
  - New column: tick_logs.run_id     → FK simulation_runs.id
  - New column: simulation_logs.run_id → FK simulation_runs.id
  - New column: companies.is_seed    (bool, default True)
  - New column: suppliers.is_seed    (bool, default True)
  - Dropped: tick_logs.tick_number unique constraint
             (same tick_number can now occur in multiple runs)
"""

from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel
from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ------------------------------------------------------------------
    # 1. Create simulation_runs table
    # ------------------------------------------------------------------
    op.create_table(
        "simulation_runs",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("started_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()")),
        sa.Column("stopped_at", sa.DateTime, nullable=True),
        sa.Column("tick_count", sa.Integer, nullable=False, server_default="0"),
    )

    # ------------------------------------------------------------------
    # 2. Add run_id FK to transactions
    # ------------------------------------------------------------------
    op.add_column(
        "transactions",
        sa.Column("run_id", sa.Integer, sa.ForeignKey("simulation_runs.id"), nullable=True),
    )
    op.create_index("ix_transactions_run_id", "transactions", ["run_id"])

    # ------------------------------------------------------------------
    # 3. Add run_id FK to events
    # ------------------------------------------------------------------
    op.add_column(
        "events",
        sa.Column("run_id", sa.Integer, sa.ForeignKey("simulation_runs.id"), nullable=True),
    )
    op.create_index("ix_events_run_id", "events", ["run_id"])

    # ------------------------------------------------------------------
    # 4. Drop unique constraint on tick_logs.tick_number,
    #    then add run_id FK
    # ------------------------------------------------------------------
    # PostgreSQL auto-names a UniqueConstraint("tick_number") as
    # "tick_logs_tick_number_key" (SQLAlchemy default naming convention).
    op.drop_constraint("tick_logs_tick_number_key", "tick_logs", type_="unique")
    op.add_column(
        "tick_logs",
        sa.Column("run_id", sa.Integer, sa.ForeignKey("simulation_runs.id"), nullable=True),
    )
    op.create_index("ix_tick_logs_run_id", "tick_logs", ["run_id"])

    # ------------------------------------------------------------------
    # 5. Add run_id FK to simulation_logs
    # ------------------------------------------------------------------
    op.add_column(
        "simulation_logs",
        sa.Column("run_id", sa.Integer, sa.ForeignKey("simulation_runs.id"), nullable=True),
    )
    op.create_index("ix_simulation_logs_run_id", "simulation_logs", ["run_id"])

    # ------------------------------------------------------------------
    # 6. Add is_seed to companies (default True — existing rows are seed)
    # ------------------------------------------------------------------
    op.add_column(
        "companies",
        sa.Column("is_seed", sa.Boolean, nullable=False, server_default="true"),
    )

    # ------------------------------------------------------------------
    # 7. Add is_seed to suppliers (default True — existing rows are seed)
    # ------------------------------------------------------------------
    op.add_column(
        "suppliers",
        sa.Column("is_seed", sa.Boolean, nullable=False, server_default="true"),
    )


def downgrade() -> None:
    # Reverse in opposite order
    op.drop_column("suppliers", "is_seed")
    op.drop_column("companies", "is_seed")

    op.drop_index("ix_simulation_logs_run_id", table_name="simulation_logs")
    op.drop_column("simulation_logs", "run_id")

    op.drop_index("ix_tick_logs_run_id", table_name="tick_logs")
    op.drop_column("tick_logs", "run_id")
    op.create_unique_constraint("tick_logs_tick_number_key", "tick_logs", ["tick_number"])

    op.drop_index("ix_events_run_id", table_name="events")
    op.drop_column("events", "run_id")

    op.drop_index("ix_transactions_run_id", table_name="transactions")
    op.drop_column("transactions", "run_id")

    op.drop_table("simulation_runs")
