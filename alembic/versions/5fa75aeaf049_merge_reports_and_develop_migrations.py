"""merge reports and develop migrations

Revision ID: 5fa75aeaf049
Revises: 7a2f4c91b8d0, 3c7f543632f5
Create Date: 2026-06-03 16:54:26.436939

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel


# revision identifiers, used by Alembic.
revision: str = '5fa75aeaf049'
down_revision: Union[str, Sequence[str], None] = ('7a2f4c91b8d0', '3c7f543632f5')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
