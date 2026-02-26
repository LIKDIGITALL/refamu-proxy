"""Add roles, API keys, audit logs, and publish_status columns

Revision ID: b4c2d5e6f7a8
Revises: a3f1b2c4d5e6
Create Date: 2026-02-25 16:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b4c2d5e6f7a8'
down_revision = 'a3f1b2c4d5e6'
branch_labels = None
depends_on = None


def upgrade():
    # --- New tables ---

    op.create_table('api_keys',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('key_hash', sa.String(length=256), nullable=False),
        sa.Column('prefix', sa.String(length=16), nullable=False),
        sa.Column('label', sa.String(length=200), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('last_used_at', sa.DateTime(), nullable=True),
        sa.Column('expires_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_api_keys_prefix'), 'api_keys', ['prefix'], unique=False)

    op.create_table('audit_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('action', sa.String(length=50), nullable=False),
        sa.Column('entity_type', sa.String(length=100), nullable=False),
        sa.Column('entity_id', sa.Integer(), nullable=False),
        sa.Column('changes', sa.JSON(), nullable=True),
        sa.Column('ip_address', sa.String(length=45), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    # --- Add roles to users ---

    op.add_column('users', sa.Column('roles', sa.String(length=200), nullable=False, server_default='user'))

    # Set existing users to admin role
    op.execute("UPDATE users SET roles = 'admin,manager,user'")

    # --- Add publish_status + audit columns to CNSS data tables ---

    _publish_cols = [
        ('publish_status', sa.String(length=20), False, 'published'),
        ('created_by_id', sa.Integer(), True, None),
        ('updated_by_id', sa.Integer(), True, None),
        ('published_by_id', sa.Integer(), True, None),
        ('published_at', sa.DateTime(), True, None),
    ]

    cnss_tables = [
        'actes_medicaux', 'produits_pharmaceutiques', 'tarifs',
        'sejours_hospitaliers', 'prestataires', 'prescripteurs',
    ]

    tns_tables = [
        'tns_categories', 'tns_actes', 'tns_acte_tarifs_prestataire',
        'tns_actes_hospitalisation', 'tns_produits_sante', 'tns_groupes',
    ]

    all_tables = cnss_tables + tns_tables

    for table in all_tables:
        for col_name, col_type, nullable, default in _publish_cols:
            kw = {}
            if default is not None:
                kw['server_default'] = default
            op.add_column(table, sa.Column(col_name, col_type, nullable=nullable, **kw))

        # Add FK constraints for audit columns
        for col_name in ('created_by_id', 'updated_by_id', 'published_by_id'):
            op.create_foreign_key(
                f'fk_{table}_{col_name}', table, 'users',
                [col_name], ['id']
            )

        # Index on publish_status
        op.create_index(f'ix_{table}_publish_status', table, ['publish_status'], unique=False)


def downgrade():
    cnss_tables = [
        'actes_medicaux', 'produits_pharmaceutiques', 'tarifs',
        'sejours_hospitaliers', 'prestataires', 'prescripteurs',
    ]

    tns_tables = [
        'tns_categories', 'tns_actes', 'tns_acte_tarifs_prestataire',
        'tns_actes_hospitalisation', 'tns_produits_sante', 'tns_groupes',
    ]

    all_tables = cnss_tables + tns_tables

    for table in all_tables:
        op.drop_index(f'ix_{table}_publish_status', table_name=table)
        for col_name in ('created_by_id', 'updated_by_id', 'published_by_id'):
            op.drop_constraint(f'fk_{table}_{col_name}', table, type_='foreignkey')
        for col_name in ('publish_status', 'created_by_id', 'updated_by_id', 'published_by_id', 'published_at'):
            op.drop_column(table, col_name)

    op.drop_column('users', 'roles')
    op.drop_table('audit_logs')
    op.drop_index(op.f('ix_api_keys_prefix'), table_name='api_keys')
    op.drop_table('api_keys')
