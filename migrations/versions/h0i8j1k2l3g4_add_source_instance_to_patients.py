"""add source_instance to patients

Revision ID: h0i8j1k2l3g4
Revises: g9h7i0j1k2f3
Create Date: 2026-03-06
"""
from alembic import op
import sqlalchemy as sa

revision = "h0i8j1k2l3g4"
down_revision = "g9h7i0j1k2f3"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "patients",
        sa.Column("source_instance", sa.String(100), nullable=True),
    )
    op.create_index(
        "ix_patients_source_instance", "patients", ["source_instance"]
    )


def downgrade():
    op.drop_index("ix_patients_source_instance", table_name="patients")
    op.drop_column("patients", "source_instance")
