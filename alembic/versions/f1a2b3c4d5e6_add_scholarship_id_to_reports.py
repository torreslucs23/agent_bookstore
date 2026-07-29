"""add scholarship_id to reports

Revision ID: f1a2b3c4d5e6
Revises: 10a2987a6340
Create Date: 2026-07-01

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "f1a2b3c4d5e6"
down_revision: Union[str, Sequence[str], None] = "10a2987a6340"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "reports",
        sa.Column("scholarship_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_reports_scholarship_id",
        "reports",
        "scholarships",
        ["scholarship_id"],
        ["id"],
    )


def downgrade() -> None:
    op.drop_constraint("fk_reports_scholarship_id", "reports", type_="foreignkey")
    op.drop_column("reports", "scholarship_id")
