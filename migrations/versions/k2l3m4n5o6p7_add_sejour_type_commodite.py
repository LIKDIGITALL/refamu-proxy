"""add sejour type commodite

Revision ID: k2l3m4n5o6p7
Revises: patient_main_geo
Create Date: 2026-06-28 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "k2l3m4n5o6p7"
down_revision = "patient_main_geo"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("sejours_hospitaliers", schema=None) as batch_op:
        batch_op.add_column(sa.Column("type_commodite", sa.String(length=50), nullable=True))
        batch_op.create_index(
            batch_op.f("ix_sejours_hospitaliers_type_commodite"),
            ["type_commodite"],
            unique=False,
        )


def downgrade():
    with op.batch_alter_table("sejours_hospitaliers", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_sejours_hospitaliers_type_commodite"))
        batch_op.drop_column("type_commodite")
