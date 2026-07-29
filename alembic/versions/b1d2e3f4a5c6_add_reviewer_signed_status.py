"""add reviewer_signed report status

Revision ID: b1d2e3f4a5c6
Revises: a9e3b1c2d4f7
Create Date: 2026-06-09 00:01:00.000000

"""
from typing import Sequence, Union

from alembic import op

revision: str = 'b1d2e3f4a5c6'
down_revision: Union[str, Sequence[str], None] = 'a9e3b1c2d4f7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OLD_VALUES = "('draft', 'submitted', 'signature_pending', 'correction_requested', 'received')"
NEW_VALUES = "('draft', 'submitted', 'signature_pending', 'correction_requested', 'reviewer_signed', 'received')"


def upgrade() -> None:
    op.drop_constraint('ck_reports_status', 'reports', type_='check')
    op.create_check_constraint('ck_reports_status', 'reports', f"status IN {NEW_VALUES}")


def downgrade() -> None:
    op.drop_constraint('ck_reports_status', 'reports', type_='check')
    op.create_check_constraint('ck_reports_status', 'reports', f"status IN {OLD_VALUES}")
