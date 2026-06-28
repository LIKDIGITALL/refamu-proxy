"""Add TNS eligibility fields to patients

Revision ID: j1k2l3m4n5o6
Revises: 0351c9afc8dc
Create Date: 2026-05-20 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "j1k2l3m4n5o6"
down_revision = "0351c9afc8dc"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("patients", schema=None) as batch_op:
        batch_op.add_column(sa.Column("eligibility_state", sa.String(length=50), nullable=True))
        batch_op.add_column(sa.Column("eligibility_block_reason", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("eligibility_reason", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("eligibility_checked_at", sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column("deactivation_reason", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("subscription_status", sa.String(length=50), nullable=True))
        batch_op.add_column(sa.Column("subscription_end_date", sa.Date(), nullable=True))
        batch_op.add_column(sa.Column("supplementary_status", sa.String(length=50), nullable=True))
        batch_op.add_column(sa.Column("main_insured_subscription_status", sa.String(length=50), nullable=True))
        batch_op.add_column(sa.Column("main_insured_subscription_end_date", sa.Date(), nullable=True))
        batch_op.add_column(sa.Column("main_insured_supplementary_status", sa.String(length=50), nullable=True))


def downgrade():
    with op.batch_alter_table("patients", schema=None) as batch_op:
        batch_op.drop_column("main_insured_supplementary_status")
        batch_op.drop_column("main_insured_subscription_end_date")
        batch_op.drop_column("main_insured_subscription_status")
        batch_op.drop_column("supplementary_status")
        batch_op.drop_column("subscription_end_date")
        batch_op.drop_column("subscription_status")
        batch_op.drop_column("deactivation_reason")
        batch_op.drop_column("eligibility_checked_at")
        batch_op.drop_column("eligibility_reason")
        batch_op.drop_column("eligibility_block_reason")
        batch_op.drop_column("eligibility_state")
