"""add reports and documents

Revision ID: 7a2f4c91b8d0
Revises: 388866892f44
Create Date: 2026-05-31 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel


revision: str = '7a2f4c91b8d0'
down_revision: Union[str, Sequence[str], None] = '388866892f44'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'documents',
        sa.Column('collaborator_id', sa.Integer(), nullable=True),
        sa.Column('project_id', sa.Integer(), nullable=True),
        sa.Column('name', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column('file_url', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column('document_scope', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column('reference_month', sa.Integer(), nullable=True),
        sa.Column('reference_year', sa.Integer(), nullable=True),
        sa.Column('file_name', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column('file_type', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column('file_size', sa.Integer(), nullable=True),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "document_scope IN ('collaborator', 'project', 'monthly', 'admission')",
            name='ck_documents_document_scope',
        ),
        sa.ForeignKeyConstraint(['collaborator_id'], ['collaborators.id']),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'reports',
        sa.Column('collaborator_id', sa.Integer(), nullable=False),
        sa.Column('project_id', sa.Integer(), nullable=True),
        sa.Column('reference_month', sa.Integer(), nullable=False),
        sa.Column('reference_year', sa.Integer(), nullable=False),
        sa.Column('activities', sa.JSON(), nullable=True),
        sa.Column('status', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column('submitted_at', sa.DateTime(), nullable=True),
        sa.Column('reviewed_by', sa.Integer(), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(), nullable=True),
        sa.Column('correction_reason', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column('title', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            'reference_month >= 1 AND reference_month <= 12',
            name='ck_reports_reference_month',
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'signature_pending', 'correction_requested', 'received')",
            name='ck_reports_status',
        ),
        sa.ForeignKeyConstraint(['collaborator_id'], ['collaborators.id']),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id']),
        sa.ForeignKeyConstraint(['reviewed_by'], ['collaborators.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'collaborator_id',
            'reference_month',
            'reference_year',
            name='uq_reports_collaborator_reference',
        ),
    )


def downgrade() -> None:
    op.drop_table('reports')
    op.drop_table('documents')
