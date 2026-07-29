"""add scholarship contract fields

Revision ID: d4e5f6a7b8c9
Revises: b1d2e3f4a5c6
Create Date: 2026-06-10

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, Sequence[str], None] = "b1d2e3f4a5c6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("scholarships", sa.Column("rg", sa.String(length=30), nullable=True))
    op.add_column(
        "scholarships",
        sa.Column("matricula", sa.String(length=100), nullable=True),
    )
    op.add_column("scholarships", sa.Column("cnpj_ies", sa.String(length=30), nullable=True))
    op.add_column(
        "scholarships",
        sa.Column("endereco_ies", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "scholarships",
        sa.Column("supervisor_ies", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "scholarships",
        sa.Column("supervisor_cais", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "scholarships",
        sa.Column("numero_contrato", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "scholarships",
        sa.Column("horario_inicio", sa.String(length=20), nullable=True),
    )
    op.add_column(
        "scholarships",
        sa.Column("horario_fim", sa.String(length=20), nullable=True),
    )
    op.add_column("scholarships", sa.Column("horas", sa.String(length=20), nullable=True))


def downgrade() -> None:
    op.drop_column("scholarships", "horas")
    op.drop_column("scholarships", "horario_fim")
    op.drop_column("scholarships", "horario_inicio")
    op.drop_column("scholarships", "numero_contrato")
    op.drop_column("scholarships", "supervisor_cais")
    op.drop_column("scholarships", "supervisor_ies")
    op.drop_column("scholarships", "endereco_ies")
    op.drop_column("scholarships", "cnpj_ies")
    op.drop_column("scholarships", "matricula")
    op.drop_column("scholarships", "rg")
