"""Widen prescripteurs columns to Text

Revision ID: c5d3e6f7g8b9
Revises: b4c2d5e6f7a8
Create Date: 2026-02-25 19:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c5d3e6f7g8b9'
down_revision = 'b4c2d5e6f7a8'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column('prescripteurs', 'code',
                    existing_type=sa.String(20),
                    type_=sa.String(50),
                    existing_nullable=False)
    op.alter_column('prescripteurs', 'nom',
                    existing_type=sa.String(200),
                    type_=sa.Text(),
                    existing_nullable=False)
    op.alter_column('prescripteurs', 'prenom',
                    existing_type=sa.String(200),
                    type_=sa.Text(),
                    existing_nullable=True)
    op.alter_column('prescripteurs', 'specialite',
                    existing_type=sa.String(200),
                    type_=sa.Text(),
                    existing_nullable=True)
    op.alter_column('prescripteurs', 'corps',
                    existing_type=sa.String(200),
                    type_=sa.Text(),
                    existing_nullable=True)
    op.alter_column('prescripteurs', 'telephone',
                    existing_type=sa.String(100),
                    type_=sa.Text(),
                    existing_nullable=True)
    op.alter_column('prescripteurs', 'telephone2',
                    existing_type=sa.String(100),
                    type_=sa.Text(),
                    existing_nullable=True)
    op.alter_column('prescripteurs', 'email',
                    existing_type=sa.String(200),
                    type_=sa.Text(),
                    existing_nullable=True)
    op.alter_column('prescripteurs', 'adresse',
                    existing_type=sa.String(500),
                    type_=sa.Text(),
                    existing_nullable=True)
    op.alter_column('prescripteurs', 'fax',
                    existing_type=sa.String(100),
                    type_=sa.Text(),
                    existing_nullable=True)
    op.alter_column('prescripteurs', 'num_carte_identite',
                    existing_type=sa.String(100),
                    type_=sa.Text(),
                    existing_nullable=True)


def downgrade():
    op.alter_column('prescripteurs', 'num_carte_identite',
                    existing_type=sa.Text(),
                    type_=sa.String(100),
                    existing_nullable=True)
    op.alter_column('prescripteurs', 'fax',
                    existing_type=sa.Text(),
                    type_=sa.String(100),
                    existing_nullable=True)
    op.alter_column('prescripteurs', 'adresse',
                    existing_type=sa.Text(),
                    type_=sa.String(500),
                    existing_nullable=True)
    op.alter_column('prescripteurs', 'email',
                    existing_type=sa.Text(),
                    type_=sa.String(200),
                    existing_nullable=True)
    op.alter_column('prescripteurs', 'telephone2',
                    existing_type=sa.Text(),
                    type_=sa.String(100),
                    existing_nullable=True)
    op.alter_column('prescripteurs', 'telephone',
                    existing_type=sa.Text(),
                    type_=sa.String(100),
                    existing_nullable=True)
    op.alter_column('prescripteurs', 'corps',
                    existing_type=sa.Text(),
                    type_=sa.String(200),
                    existing_nullable=True)
    op.alter_column('prescripteurs', 'specialite',
                    existing_type=sa.Text(),
                    type_=sa.String(200),
                    existing_nullable=True)
    op.alter_column('prescripteurs', 'prenom',
                    existing_type=sa.Text(),
                    type_=sa.String(200),
                    existing_nullable=True)
    op.alter_column('prescripteurs', 'nom',
                    existing_type=sa.Text(),
                    type_=sa.String(200),
                    existing_nullable=False)
    op.alter_column('prescripteurs', 'code',
                    existing_type=sa.String(50),
                    type_=sa.String(20),
                    existing_nullable=False)
