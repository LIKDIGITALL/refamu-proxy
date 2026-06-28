"""Remove allowed_regimes from instance_filter.

Revision ID: remove_allowed_regimes
Revises: add_regime_instance_tables
Create Date: 2026-03-15
"""
from alembic import op
import sqlalchemy as sa

revision = 'remove_allowed_regimes'
down_revision = 'add_regime_instance_tables'
branch_labels = None
depends_on = None


def upgrade():
    # Remove allowed_regimes column if it exists
    op.drop_column('instance_filter', 'allowed_regimes')


def downgrade():
    op.add_column('instance_filter', sa.Column('allowed_regimes', sa.JSON(), nullable=True))
