"""Add permissions column to users

Revision ID: add_user_permissions
Revises: widen_amu_number
Create Date: 2026-04-06
"""
from alembic import op
import sqlalchemy as sa

revision = 'add_user_permissions'
down_revision = 'widen_amu_number'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'users',
        sa.Column('permissions', sa.Text(), nullable=True, server_default=''),
    )


def downgrade():
    op.drop_column('users', 'permissions')
