"""content_items

Revision ID: c8d2e3f4a5b6
Revises: b7c1d2e3f4a5
Create Date: 2026-12-19 12:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'c8d2e3f4a5b6'
down_revision = 'b7c1d2e3f4a5'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('content_items',
    sa.Column('id', sa.String(length=64), nullable=False),
    sa.Column('user_id', sa.String(length=64), nullable=False),
    sa.Column('skill', sa.String(length=64), nullable=False),
    sa.Column('type', sa.String(length=64), nullable=False),
    sa.Column('module_type', sa.String(length=64), nullable=False),
    sa.Column('payload', sa.JSON(), nullable=False),
    sa.Column('answer_key', sa.JSON(), nullable=False),
    sa.Column('difficulty', sa.Float(), nullable=False),
    sa.Column('sub_skills', sa.JSON(), nullable=False),
    sa.Column('planned_task_id', sa.String(length=64), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("skill IN ('reading', 'listening', 'writing', 'speaking')", name=op.f('ck_content_items_skill_valid')),
    sa.CheckConstraint('difficulty BETWEEN 0 AND 1', name=op.f('ck_content_items_difficulty_range')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_content_items_user_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_content_items'))
    )
    op.create_index(op.f('ix_content_items_user_id'), 'content_items', ['user_id'])


def downgrade():
    op.drop_table('content_items')
