"""practice_sessions

Revision ID: d9e3f4a5b6c7
Revises: c8d2e3f4a5b6
Create Date: 2026-12-19 12:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'd9e3f4a5b6c7'
down_revision = 'c8d2e3f4a5b6'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('practice_sessions',
    sa.Column('session_id', sa.String(length=64), nullable=False),
    sa.Column('user_id', sa.String(length=64), nullable=False),
    sa.Column('content_id', sa.String(length=64), nullable=False),
    sa.Column('event', sa.JSON(), nullable=False),
    sa.Column('result', sa.JSON(), nullable=False),
    sa.Column('planner_status', sa.String(length=64), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("planner_status IN ('pending', 'accepted', 'rejected')", name=op.f('ck_practice_sessions_planner_status_valid')),
    sa.ForeignKeyConstraint(['content_id'], ['content_items.id'], name=op.f('fk_practice_sessions_content_id')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_practice_sessions_user_id')),
    sa.PrimaryKeyConstraint('session_id', name=op.f('pk_practice_sessions')),
    sa.UniqueConstraint('content_id', name=op.f('uq_practice_sessions_content_id'))
    )
    op.create_index(op.f('ix_practice_sessions_user_id'), 'practice_sessions', ['user_id'])


def downgrade():
    op.drop_table('practice_sessions')
