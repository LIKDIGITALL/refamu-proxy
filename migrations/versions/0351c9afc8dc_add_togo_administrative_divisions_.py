"""Add Togo administrative divisions (regions, prefectures, communes)

Revision ID: 0351c9afc8dc
Revises: df64d2add14b
Create Date: 2026-04-25 03:59:31.388778

"""
from alembic import op
import sqlalchemy as sa


revision = '0351c9afc8dc'
down_revision = 'df64d2add14b'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'regions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('code', sa.String(length=10), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.UniqueConstraint('code', name='uq_regions_code'),
        sa.UniqueConstraint('name', name='uq_regions_name'),
    )
    op.create_index('ix_regions_code', 'regions', ['code'])

    op.create_table(
        'prefectures',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('code', sa.String(length=10), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('region_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['region_id'], ['regions.id']),
        sa.UniqueConstraint('code', name='uq_prefectures_code'),
        sa.UniqueConstraint('name', 'region_id', name='uq_prefecture_name_region'),
    )
    op.create_index('ix_prefectures_code', 'prefectures', ['code'])
    op.create_index('ix_prefectures_region_id', 'prefectures', ['region_id'])

    op.create_table(
        'communes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('code', sa.String(length=10), nullable=False),
        sa.Column('name', sa.String(length=150), nullable=False),
        sa.Column('prefecture_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['prefecture_id'], ['prefectures.id']),
        sa.UniqueConstraint('code', name='uq_communes_code'),
        sa.UniqueConstraint('name', 'prefecture_id', name='uq_commune_name_prefecture'),
    )
    op.create_index('ix_communes_code', 'communes', ['code'])
    op.create_index('ix_communes_prefecture_id', 'communes', ['prefecture_id'])


def downgrade():
    op.drop_index('ix_communes_prefecture_id', table_name='communes')
    op.drop_index('ix_communes_code', table_name='communes')
    op.drop_table('communes')
    op.drop_index('ix_prefectures_region_id', table_name='prefectures')
    op.drop_index('ix_prefectures_code', table_name='prefectures')
    op.drop_table('prefectures')
    op.drop_index('ix_regions_code', table_name='regions')
    op.drop_table('regions')
