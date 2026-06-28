"""Add cardamu_db_config table.

Revision ID: cardamu_db_config
Revises: remove_allowed_regimes
Create Date: 2026-03-15
"""
from alembic import op
import sqlalchemy as sa

revision = 'cardamu_db_config'
down_revision = 'remove_allowed_regimes'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'cardamu_db_config',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('regime', sa.String(length=20), nullable=False),
        sa.Column('regime_name', sa.String(length=100), nullable=False),
        sa.Column('db_host', sa.String(length=255), nullable=False),
        sa.Column('db_port', sa.Integer(), nullable=False, server_default='5432'),
        sa.Column('db_name', sa.String(length=100), nullable=False),
        sa.Column('db_user', sa.String(length=100), nullable=False),
        sa.Column('db_password', sa.String(length=255), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('last_sync', sa.DateTime(), nullable=True),
        sa.Column('sync_status', sa.String(length=20), nullable=False, server_default='idle'),
        sa.Column('last_error', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('regime')
    )
    op.create_index(op.f('ix_cardamu_db_config_regime'), 'cardamu_db_config', ['regime'], unique=True)


def downgrade():
    op.drop_index(op.f('ix_cardamu_db_config_regime'), table_name='cardamu_db_config')
    op.drop_table('cardamu_db_config')
