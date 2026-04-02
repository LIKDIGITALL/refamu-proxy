"""Widen amu_number column from varchar(20) to varchar(100)

Revision ID: widen_amu_number
Revises: cardamu_db_config
Create Date: 2026-04-02
"""
from alembic import op
import sqlalchemy as sa

revision = 'widen_amu_number'
down_revision = 'cardamu_db_config'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column(
        'patients',
        'amu_number',
        existing_type=sa.String(20),
        type_=sa.String(100),
        existing_nullable=False,
    )


def downgrade():
    op.alter_column(
        'patients',
        'amu_number',
        existing_type=sa.String(100),
        type_=sa.String(20),
        existing_nullable=False,
    )
