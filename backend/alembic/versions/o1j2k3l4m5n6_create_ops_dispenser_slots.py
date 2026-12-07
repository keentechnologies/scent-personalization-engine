"""create ops_dispenser_slots table

Revision ID: o1j2k3l4m5n6
Revises: n0i1j2k3l4m5
Create Date: 2026-08-15 20:51:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = 'o1j2k3l4m5n6'
down_revision: Union[str, Sequence[str], None] = 'n0i1j2k3l4m5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Check if table already exists (in case created by metadata)
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    if 'ops_dispenser_slots' not in inspector.get_table_names():
        op.create_table(
            'ops_dispenser_slots',
            sa.Column('slot_number', sa.Integer(), nullable=False),
            sa.Column('accord_id', sa.String(), nullable=True),
            sa.Column('accord_name', sa.String(length=100), nullable=True),
            sa.Column('current_volume_ml', sa.Numeric(precision=6, scale=2), nullable=False, server_default='50.00'),
            sa.Column('max_capacity_ml', sa.Numeric(precision=6, scale=2), nullable=False, server_default='50.00'),
            sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
            sa.Column('last_refilled_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
            sa.Column('updated_by_user_id', postgresql.UUID(as_uuid=True), nullable=True),
            sa.ForeignKeyConstraint(['accord_id'], ['master_accord_table.key'], ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['updated_by_user_id'], ['ops_user_credentials.id']),
            sa.PrimaryKeyConstraint('slot_number')
        )
        op.create_index(op.f('ix_ops_dispenser_slots_accord_id'), 'ops_dispenser_slots', ['accord_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_ops_dispenser_slots_accord_id'), table_name='ops_dispenser_slots')
    op.drop_table('ops_dispenser_slots')
