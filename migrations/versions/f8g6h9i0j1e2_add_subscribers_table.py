"""Add subscribers table

Revision ID: f8g6h9i0j1e2
Revises: e7f5g8h9i0d1
Create Date: 2026-03-01 14:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f8g6h9i0j1e2'
down_revision = 'e7f5g8h9i0d1'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('subscribers',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('reply_exchange', sa.String(length=255), nullable=False),
        sa.Column('entity_type', sa.String(length=100), nullable=False),
        sa.Column('registered_at', sa.DateTime(), nullable=False),
        sa.Column('last_notified_at', sa.DateTime(), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('reply_exchange', 'entity_type', name='uq_subscriber_exchange_entity'),
    )
    op.create_index('ix_subscribers_reply_exchange', 'subscribers', ['reply_exchange'])
    op.create_index('ix_subscribers_entity_type', 'subscribers', ['entity_type'])


def downgrade():
    op.drop_index('ix_subscribers_entity_type', table_name='subscribers')
    op.drop_index('ix_subscribers_reply_exchange', table_name='subscribers')
    op.drop_table('subscribers')
