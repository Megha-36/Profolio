"""Add required and preferred ATS keyword classification.

Revision ID: 20261214_ats_requirements
Revises: 20261214_seed_templates
Create Date: 2026-12-14
"""

from alembic import op
import sqlalchemy as sa


revision = '20261214_ats_requirements'
down_revision = '20261214_seed_templates'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('ats_analyses') as batch_op:
        batch_op.add_column(sa.Column('required_keywords', sa.JSON(), nullable=False, server_default='[]'))
        batch_op.add_column(sa.Column('preferred_keywords', sa.JSON(), nullable=False, server_default='[]'))


def downgrade():
    with op.batch_alter_table('ats_analyses') as batch_op:
        batch_op.drop_column('preferred_keywords')
        batch_op.drop_column('required_keywords')
