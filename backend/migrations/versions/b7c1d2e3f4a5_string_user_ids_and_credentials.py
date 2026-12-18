"""string user ids and credentials

User ids become strings ("u_1") and the password moves to user_credentials, to
match docs/data-model.md. Existing accounts are kept.

Revision ID: b7c1d2e3f4a5
Revises: ae8e205f5d09
Create Date: 2026-12-19 12:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'b7c1d2e3f4a5'
down_revision = 'ae8e205f5d09'
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    old_users = connection.execute(sa.text(
        'SELECT id, email, name, password_hash, created_at FROM users'
    )).mappings().all()
    op.drop_index('ix_users_email', table_name='users')
    op.drop_table('users')

    op.create_table('users',
    sa.Column('id', sa.String(length=64), nullable=False),
    sa.Column('email', sa.String(length=255), nullable=False),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('role', sa.String(length=64), nullable=False),
    sa.Column('timezone', sa.String(length=64), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.CheckConstraint("role IN ('student', 'admin')", name=op.f('ck_users_role_valid')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
    sa.UniqueConstraint('email', name=op.f('uq_users_email'))
    )
    credentials = op.create_table('user_credentials',
    sa.Column('user_id', sa.String(length=64), nullable=False),
    sa.Column('password_hash', sa.String(length=255), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_user_credentials_user_id')),
    sa.PrimaryKeyConstraint('user_id', name=op.f('pk_user_credentials'))
    )
    for row in old_users:
        user_id = f"u_{row['id']}"
        connection.execute(sa.text(
            'INSERT INTO users (id, email, name, role, timezone, created_at) '
            "VALUES (:id, :email, :name, 'student', 'UTC', :created_at)"
        ), {'id': user_id, 'email': row['email'], 'name': row['name'], 'created_at': row['created_at']})
        connection.execute(credentials.insert().values(
            user_id=user_id, password_hash=row['password_hash']
        ))


def downgrade():
    raise NotImplementedError('User ids cannot be turned back into integers.')
