"""service_usage

Revision ID: f1a5b6c7d8e9
Revises: e0f4a5b6c7d8
Create Date: 2026-12-20 18:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'f1a5b6c7d8e9'
down_revision = 'e0f4a5b6c7d8'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('service_usage',
    sa.Column('service', sa.String(length=16), nullable=False),
    sa.Column('month', sa.String(length=7), nullable=False),
    sa.Column('used', sa.Integer(), nullable=False),
    sa.CheckConstraint('used >= 0', name=op.f('ck_service_usage_used_not_negative')),
    sa.PrimaryKeyConstraint('service', 'month', name=op.f('pk_service_usage'))
    )


def downgrade():
    op.drop_table('service_usage')
