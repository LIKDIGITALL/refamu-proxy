"""Add types_prestataire lookup table with niveau_soins

Revision ID: d6e4f7g8h9c0
Revises: c5d3e6f7g8b9
Create Date: 2026-02-25 20:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from datetime import datetime


# revision identifiers, used by Alembic.
revision = 'd6e4f7g8h9c0'
down_revision = 'c5d3e6f7g8b9'
branch_labels = None
depends_on = None


# Mapping of type prestataire -> niveau_soins
SEED_DATA = [
    # Niveau 0 — Points de vente
    ("PHARMACIE", 0),
    ("DEPOT PHARMACEUTIQUE", 0),
    ("DEPOT PHARMACIE", 0),
    ("CENTRE DE LUNETTERIE", 0),
    ("CENTRE D'APPAREILLAGE", 0),
    # Niveau 1 — Soins primaires
    ("USP", 1),
    ("USP type I", 1),
    ("USP type II", 1),
    ("HOPITAL DE DISTRICT", 1),
    ("INFIRMERIE", 1),
    ("DISPENSAIRE", 1),
    ("PMI", 1),
    ("CMS", 1),
    ("HPS", 1),
    ("CABINET PRIVE", 1),
    ("CLINIQUE PRIVE", 1),
    ("POLYCLINIQUE", 1),
    # Niveau 2
    ("CHR", 2),
    # Niveau 3
    ("CHU", 3),
    # Niveau 4
    ("NIVEAU DE SOINS 4", 4),
]


def upgrade():
    types_table = op.create_table('types_prestataire',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('nom', sa.String(length=200), nullable=False),
        sa.Column('niveau_soins', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('nom'),
    )
    op.create_index('ix_types_prestataire_nom', 'types_prestataire', ['nom'])

    # Seed data
    now = datetime.utcnow()
    op.bulk_insert(types_table, [
        {"nom": nom, "niveau_soins": niveau, "created_at": now}
        for nom, niveau in SEED_DATA
    ])

    # Also insert any existing types from the database that are not in SEED_DATA
    # (handled via a raw SQL to avoid missing any)
    conn = op.get_bind()
    seed_noms = {nom.upper() for nom, _ in SEED_DATA}

    # Collect all distinct types from tarifs, sejours, prestataires
    existing = set()
    for table, col in [("tarifs", "type_prestataire"),
                       ("sejours_hospitaliers", "type_prestataire"),
                       ("prestataires", "type_prestataire")]:
        try:
            rows = conn.execute(
                sa.text(f"SELECT DISTINCT {col} FROM {table} WHERE {col} IS NOT NULL AND {col} != ''")
            ).fetchall()
            for row in rows:
                existing.add(row[0])
        except Exception:
            pass

    for tp in sorted(existing):
        if tp.upper().strip() not in seed_noms:
            conn.execute(
                sa.text("INSERT INTO types_prestataire (nom, niveau_soins, created_at) VALUES (:nom, :niveau, :now)"),
                {"nom": tp.strip(), "niveau": 1, "now": now},
            )


def downgrade():
    op.drop_index('ix_types_prestataire_nom', table_name='types_prestataire')
    op.drop_table('types_prestataire')
