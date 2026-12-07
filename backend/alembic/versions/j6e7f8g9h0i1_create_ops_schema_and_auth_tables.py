"""create ops_user_credentials and ops_user_role_assignments tables in public schema

Revision ID: j6e7f8g9h0i1
Revises: ae4c3f368750, i5d6e7f8g9h0
Create Date: 2026-07-25 18:21:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'j6e7f8g9h0i1'
down_revision: Union[str, Sequence[str], None] = ('ae4c3f368750', 'i5d6e7f8g9h0')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create ops_user_credentials table in public schema
    op.create_table(
        'ops_user_credentials',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('username', sa.String(length=50), nullable=False),
        sa.Column('email_or_phone', sa.String(length=100), nullable=True),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('full_name', sa.String(length=100), nullable=False),
        sa.Column('role_code', sa.String(length=50), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('username')
    )
    op.create_index(op.f('ix_ops_user_credentials_username'), 'ops_user_credentials', ['username'], unique=True)
    op.create_index(op.f('ix_ops_user_credentials_role_code'), 'ops_user_credentials', ['role_code'], unique=False)

    # 2. Create ops_user_role_assignments table in public schema
    op.create_table(
        'ops_user_role_assignments',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('role_code', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_ops_user_role_assignments_user_id'), 'ops_user_role_assignments', ['user_id'], unique=False)
    op.create_index(op.f('ix_ops_user_role_assignments_role_code'), 'ops_user_role_assignments', ['role_code'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_ops_user_role_assignments_role_code'), table_name='ops_user_role_assignments')
    op.drop_index(op.f('ix_ops_user_role_assignments_user_id'), table_name='ops_user_role_assignments')
    op.drop_table('ops_user_role_assignments')

    op.drop_index(op.f('ix_ops_user_credentials_role_code'), table_name='ops_user_credentials')
    op.drop_index(op.f('ix_ops_user_credentials_username'), table_name='ops_user_credentials')
    op.drop_table('ops_user_credentials')
