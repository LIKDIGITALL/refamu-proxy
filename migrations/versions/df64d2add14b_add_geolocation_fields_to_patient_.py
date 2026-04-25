"""Add geolocation fields to Patient (region, prefecture, commune, ville, quartier)

Revision ID: df64d2add14b
Revises: add_user_permissions
Create Date: 2026-04-25 03:38:47.812337

"""
from alembic import op
import sqlalchemy as sa


revision = 'df64d2add14b'
down_revision = 'add_user_permissions'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('patients', schema=None) as batch_op:
        batch_op.add_column(sa.Column('region', sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column('prefecture', sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column('commune', sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column('ville', sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column('quartier', sa.String(length=150), nullable=True))
        batch_op.create_index(batch_op.f('ix_patients_region'), ['region'], unique=False)
        batch_op.create_index(batch_op.f('ix_patients_prefecture'), ['prefecture'], unique=False)
        batch_op.create_index(batch_op.f('ix_patients_commune'), ['commune'], unique=False)


def downgrade():
    with op.batch_alter_table('patients', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_patients_commune'))
        batch_op.drop_index(batch_op.f('ix_patients_prefecture'))
        batch_op.drop_index(batch_op.f('ix_patients_region'))
        batch_op.drop_column('quartier')
        batch_op.drop_column('ville')
        batch_op.drop_column('commune')
        batch_op.drop_column('prefecture')
        batch_op.drop_column('region')
