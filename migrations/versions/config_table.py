"""Add config table for system settings.

Revision ID: config_table
Revises:
Create Date: 2026-03-14
"""
from alembic import op
import sqlalchemy as sa

revision = 'config_table'
down_revision = '3292ed65fd97'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'config',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('key', sa.String(length=100), nullable=False),
        sa.Column('value', sa.Text(), nullable=True),
        sa.Column('value_type', sa.String(length=20), nullable=True),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('key')
    )
    op.create_index(op.f('ix_config_key'), 'config', ['key'], unique=True)

    # Set default ICD version
    op.execute("INSERT INTO config (key, value, value_type, description) VALUES ('default_icd_version', 'icd10', 'string', 'Default ICD version for disease queries')")


def downgrade():
    op.drop_index(op.f('ix_config_key'), table_name='config')
    op.drop_table('config')
