"""add submitted report status

Revision ID: a9e3b1c2d4f7
Revises: 5fa75aeaf049
Create Date: 2026-06-09 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'a9e3b1c2d4f7'
down_revision: Union[str, Sequence[str], None] = '5fa75aeaf049'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OLD_VALUES = "('draft', 'signature_pending', 'correction_requested', 'received')"
NEW_VALUES = "('draft', 'submitted', 'signature_pending', 'correction_requested', 'received')"


def upgrade() -> None:
    op.drop_constraint('ck_reports_status', 'reports', type_='check')
    op.create_check_constraint(
        'ck_reports_status',
        'reports',
        f"status IN {NEW_VALUES}",
    )


def downgrade() -> None:
    op.drop_constraint('ck_reports_status', 'reports', type_='check')
    op.create_check_constraint(
        'ck_reports_status',
        'reports',
        f"status IN {OLD_VALUES}",
    )
