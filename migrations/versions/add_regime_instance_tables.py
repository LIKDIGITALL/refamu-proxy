"""Add regime_config and instance_filter tables.

Revision ID: add_regime_instance_tables
Revises: config_table
Create Date: 2026-03-15
"""
from alembic import op
import sqlalchemy as sa

revision = 'add_regime_instance_tables'
down_revision = 'config_table'
branch_labels = None
depends_on = None


def upgrade():
    # Create regime_config table
    op.create_table(
        'regime_config',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('code', sa.String(length=20), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('cardamu_source', sa.String(length=50), nullable=True),
        sa.Column('priority', sa.Integer(), nullable=True, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('code')
    )
    op.create_index(op.f('ix_regime_config_code'), 'regime_config', ['code'], unique=True)

    # Create instance_filter table
    op.create_table(
        'instance_filter',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('instance_code', sa.String(length=50), nullable=False),
        sa.Column('instance_name', sa.String(length=100), nullable=False),
        sa.Column('allowed_sources', sa.JSON(), nullable=True),
        sa.Column('allowed_regimes', sa.JSON(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('instance_code')
    )
    op.create_index(op.f('ix_instance_filter_instance_code'), 'instance_filter', ['instance_code'], unique=True)

    # Insert default regimes
    op.execute("""
        INSERT INTO regime_config (code, name, description, cardamu_source, priority, is_active)
        VALUES
            ('cnss', 'CNSS', 'Caisse Nationale de Sécurité Sociale', 'CARDAMU-CNSS', 1, true),
            ('tns', 'TNS', 'Tierce Non Sociale', 'CARDAMU-TNS', 2, true),
            ('inam', 'INAM', 'Institut National d''Assurance Maladie', 'CARDAMU-INAM', 3, true)
    """)


def downgrade():
    op.drop_index(op.f('ix_instance_filter_instance_code'), table_name='instance_filter')
    op.drop_table('instance_filter')
    op.drop_index(op.f('ix_regime_config_code'), table_name='regime_config')
    op.drop_table('regime_config')
