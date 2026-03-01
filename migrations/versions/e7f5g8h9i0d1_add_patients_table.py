"""Add patients table

Revision ID: e7f5g8h9i0d1
Revises: d6e4f7g8h9c0
Create Date: 2026-02-28 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'e7f5g8h9i0d1'
down_revision = 'd6e4f7g8h9c0'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('patients',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('amu_number', sa.String(length=20), nullable=False),
        sa.Column('first_name', sa.String(length=200), nullable=True),
        sa.Column('last_name', sa.String(length=200), nullable=True),
        sa.Column('full_name', sa.String(length=500), nullable=True),
        sa.Column('birth_date', sa.Date(), nullable=True),
        sa.Column('birth_place', sa.String(length=200), nullable=True),
        sa.Column('sex', sa.String(length=1), nullable=True),
        sa.Column('phone', sa.String(length=50), nullable=True),
        sa.Column('email', sa.String(length=200), nullable=True),
        sa.Column('address', sa.Text(), nullable=True),
        sa.Column('citizenship', sa.String(length=100), nullable=True, server_default='TOGO'),

        # Classification / Regime
        sa.Column('regime', sa.String(length=20), nullable=False, server_default='cnss'),
        sa.Column('is_tns', sa.Boolean(), nullable=True, server_default=sa.text('false')),
        sa.Column('branch', sa.String(length=100), nullable=True),
        sa.Column('branch_code', sa.String(length=50), nullable=True),
        sa.Column('profile', sa.String(length=100), nullable=True),
        sa.Column('profile_code', sa.String(length=50), nullable=True),
        sa.Column('amu_profile', sa.String(length=100), nullable=True),
        sa.Column('member_type', sa.String(length=50), nullable=True),

        # Carte / Assurance
        sa.Column('card_number', sa.String(length=50), nullable=True),
        sa.Column('card_type', sa.String(length=5), nullable=True),
        sa.Column('insurance_number', sa.String(length=50), nullable=True),
        sa.Column('employer_number', sa.String(length=50), nullable=True),
        sa.Column('employer_name', sa.String(length=300), nullable=True),

        # Assure principal
        sa.Column('main_insured_name', sa.String(length=300), nullable=True),
        sa.Column('main_insured_card_number', sa.String(length=50), nullable=True),

        # Famille
        sa.Column('family_id', sa.Integer(), nullable=True),
        sa.Column('relation', sa.String(length=50), nullable=True),
        sa.Column('relation_code', sa.String(length=20), nullable=True),

        # Statut
        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text('true')),
        sa.Column('is_deceased', sa.Boolean(), nullable=True, server_default=sa.text('false')),
        sa.Column('is_compliant', sa.Boolean(), nullable=True, server_default=sa.text('false')),
        sa.Column('state', sa.String(length=50), nullable=True),
        sa.Column('state_code', sa.String(length=20), nullable=True),

        # Medical
        sa.Column('blood_type', sa.String(length=5), nullable=True),
        sa.Column('medical_history', sa.Text(), nullable=True),

        # Sync
        sa.Column('sync_status', sa.String(length=20), nullable=True, server_default='pending'),
        sa.Column('last_sync_date', sa.DateTime(), nullable=True),

        # Extra
        sa.Column('extra_info', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),

        # Publish workflow + audit
        sa.Column('publish_status', sa.String(length=20), nullable=False, server_default='published'),
        sa.Column('created_by_id', sa.Integer(), nullable=True),
        sa.Column('updated_by_id', sa.Integer(), nullable=True),
        sa.Column('published_by_id', sa.Integer(), nullable=True),
        sa.Column('published_at', sa.DateTime(), nullable=True),

        sa.ForeignKeyConstraint(['created_by_id'], ['users.id'], name='fk_patients_created_by_id'),
        sa.ForeignKeyConstraint(['updated_by_id'], ['users.id'], name='fk_patients_updated_by_id'),
        sa.ForeignKeyConstraint(['published_by_id'], ['users.id'], name='fk_patients_published_by_id'),
        sa.PrimaryKeyConstraint('id'),
    )

    # Indexes
    op.create_index(op.f('ix_patients_amu_number'), 'patients', ['amu_number'], unique=True)
    op.create_index(op.f('ix_patients_regime'), 'patients', ['regime'], unique=False)
    op.create_index(op.f('ix_patients_insurance_number'), 'patients', ['insurance_number'], unique=False)
    op.create_index(op.f('ix_patients_publish_status'), 'patients', ['publish_status'], unique=False)


def downgrade():
    op.drop_index(op.f('ix_patients_publish_status'), table_name='patients')
    op.drop_index(op.f('ix_patients_insurance_number'), table_name='patients')
    op.drop_index(op.f('ix_patients_regime'), table_name='patients')
    op.drop_index(op.f('ix_patients_amu_number'), table_name='patients')
    op.drop_table('patients')
