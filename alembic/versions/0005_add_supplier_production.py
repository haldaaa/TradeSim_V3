"""Add per-supplier production capacity

Replaces the old "restock a percentage of the maximum stock" behaviour, which
made every supplier an infinite tap: 150 units per product per tick against a
measured demand of 2.9. Capacity is stored per supplier so a future event can
change one factory without touching the others.

Revision ID: 0005
Revises: 0004
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "suppliers",
        sa.Column("production_per_tick", sa.Integer, nullable=False, server_default="5"),
    )


def downgrade() -> None:
    op.drop_column("suppliers", "production_per_tick")
