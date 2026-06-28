"""add main insured geolocation fields to patients

Revision ID: patient_main_geo
Revises: j1k2l3m4n5o6
Create Date: 2026-06-27
"""
from alembic import op
import sqlalchemy as sa


revision = "patient_main_geo"
down_revision = "j1k2l3m4n5o6"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("patients", schema=None) as batch_op:
        batch_op.add_column(sa.Column("main_insured_address", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("main_insured_region", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("main_insured_prefecture", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("main_insured_commune", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("main_insured_city", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("main_insured_quartier", sa.String(length=150), nullable=True))
        batch_op.add_column(sa.Column("main_insured_country", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("main_insured_phone", sa.String(length=50), nullable=True))
        batch_op.add_column(sa.Column("main_insured_latitude", sa.String(length=50), nullable=True))
        batch_op.add_column(sa.Column("main_insured_longitude", sa.String(length=50), nullable=True))
        batch_op.add_column(sa.Column("main_insured_location_source", sa.String(length=100), nullable=True))
        batch_op.create_index(batch_op.f("ix_patients_main_insured_region"), ["main_insured_region"], unique=False)
        batch_op.create_index(batch_op.f("ix_patients_main_insured_prefecture"), ["main_insured_prefecture"], unique=False)
        batch_op.create_index(batch_op.f("ix_patients_main_insured_commune"), ["main_insured_commune"], unique=False)


def downgrade():
    with op.batch_alter_table("patients", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_patients_main_insured_commune"))
        batch_op.drop_index(batch_op.f("ix_patients_main_insured_prefecture"))
        batch_op.drop_index(batch_op.f("ix_patients_main_insured_region"))
        batch_op.drop_column("main_insured_location_source")
        batch_op.drop_column("main_insured_longitude")
        batch_op.drop_column("main_insured_latitude")
        batch_op.drop_column("main_insured_phone")
        batch_op.drop_column("main_insured_country")
        batch_op.drop_column("main_insured_quartier")
        batch_op.drop_column("main_insured_city")
        batch_op.drop_column("main_insured_commune")
        batch_op.drop_column("main_insured_prefecture")
        batch_op.drop_column("main_insured_region")
        batch_op.drop_column("main_insured_address")
