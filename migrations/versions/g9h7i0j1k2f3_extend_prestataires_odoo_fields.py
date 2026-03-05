"""extend prestataires with odoo fields

Revision ID: g9h7i0j1k2f3
Revises: f8g6h9i0j1e2
Create Date: 2026-03-03
"""
from alembic import op
import sqlalchemy as sa

revision = "g9h7i0j1k2f3"
down_revision = "f8g6h9i0j1e2"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("prestataires", sa.Column("reference", sa.String(50), nullable=True))
    op.add_column("prestataires", sa.Column("secteur", sa.String(100), nullable=True))
    op.add_column("prestataires", sa.Column("niveau_soins", sa.String(200), nullable=True))
    op.add_column("prestataires", sa.Column("district_sanitaire", sa.String(200), nullable=True))
    op.add_column("prestataires", sa.Column("actif", sa.Boolean(), nullable=False, server_default=sa.text("true")))
    op.add_column("prestataires", sa.Column("can_do_polyvalent_rea", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.add_column("prestataires", sa.Column("email", sa.String(200), nullable=True))
    op.add_column("prestataires", sa.Column("adresse", sa.Text(), nullable=True))
    op.add_column("prestataires", sa.Column("numero_employeur", sa.String(100), nullable=True))
    op.add_column("prestataires", sa.Column("banque", sa.String(200), nullable=True))
    op.add_column("prestataires", sa.Column("numero_compte", sa.String(100), nullable=True))
    op.add_column("prestataires", sa.Column("agence_code", sa.String(50), nullable=True))
    op.add_column("prestataires", sa.Column("agence_nom", sa.String(200), nullable=True))


def downgrade():
    op.drop_column("prestataires", "agence_nom")
    op.drop_column("prestataires", "agence_code")
    op.drop_column("prestataires", "numero_compte")
    op.drop_column("prestataires", "banque")
    op.drop_column("prestataires", "numero_employeur")
    op.drop_column("prestataires", "adresse")
    op.drop_column("prestataires", "email")
    op.drop_column("prestataires", "can_do_polyvalent_rea")
    op.drop_column("prestataires", "actif")
    op.drop_column("prestataires", "district_sanitaire")
    op.drop_column("prestataires", "niveau_soins")
    op.drop_column("prestataires", "secteur")
    op.drop_column("prestataires", "reference")
