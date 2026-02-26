"""Add prescripteurs table

Revision ID: a3f1b2c4d5e6
Revises: 2021cf769e92
Create Date: 2026-02-25 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a3f1b2c4d5e6'
down_revision = '2021cf769e92'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('prescripteurs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('code', sa.String(length=20), nullable=False),
        sa.Column('nom', sa.String(length=200), nullable=False),
        sa.Column('prenom', sa.String(length=200), nullable=True),
        sa.Column('specialite', sa.String(length=200), nullable=True),
        sa.Column('corps', sa.String(length=200), nullable=True),
        sa.Column('telephone', sa.String(length=100), nullable=True),
        sa.Column('telephone2', sa.String(length=100), nullable=True),
        sa.Column('email', sa.String(length=200), nullable=True),
        sa.Column('adresse', sa.String(length=500), nullable=True),
        sa.Column('fax', sa.String(length=100), nullable=True),
        sa.Column('num_carte_identite', sa.String(length=100), nullable=True),
        sa.Column('statut', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('code'),
    )
    op.create_index(op.f('ix_prescripteurs_code'), 'prescripteurs', ['code'], unique=True)
    op.create_index(op.f('ix_prescripteurs_specialite'), 'prescripteurs', ['specialite'], unique=False)
    op.create_index(op.f('ix_prescripteurs_corps'), 'prescripteurs', ['corps'], unique=False)


def downgrade():
    op.drop_index(op.f('ix_prescripteurs_corps'), table_name='prescripteurs')
    op.drop_index(op.f('ix_prescripteurs_specialite'), table_name='prescripteurs')
    op.drop_index(op.f('ix_prescripteurs_code'), table_name='prescripteurs')
    op.drop_table('prescripteurs')
