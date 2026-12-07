"""add missing ops production columns to ops_work_orders, ops_work_order_items, and ops_stage_trace_logs

Revision ID: n0i1j2k3l4m5
Revises: l8g9h0i1j2k3
Create Date: 2026-08-15 20:42:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'n0i1j2k3l4m5'
down_revision: Union[str, Sequence[str], None] = 'l8g9h0i1j2k3'
branch_labels: Union[str, Sequence[str], None] = None

depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Update ops_work_orders
    op.add_column('ops_work_orders', sa.Column('work_order_number', sa.String(length=20), nullable=True))
    op.create_index(op.f('ix_ops_work_orders_work_order_number'), 'ops_work_orders', ['work_order_number'], unique=True)

    # 2. Update ops_work_order_items
    op.add_column('ops_work_order_items', sa.Column('oid', sa.String(length=50), nullable=True))
    op.create_index(op.f('ix_ops_work_order_items_oid'), 'ops_work_order_items', ['oid'], unique=True)
    op.add_column('ops_work_order_items', sa.Column('is_held', sa.Boolean(), server_default='false', nullable=False))
    op.add_column('ops_work_order_items', sa.Column('hold_reason', sa.Text(), nullable=True))

    # 3. Update ops_stage_trace_logs
    op.add_column('ops_stage_trace_logs', sa.Column('oid', sa.String(length=50), nullable=True))
    op.add_column('ops_stage_trace_logs', sa.Column('stage_status', sa.String(length=30), server_default='COMPLETED', nullable=False))
    op.add_column('ops_stage_trace_logs', sa.Column('unit_validation_passed', sa.Boolean(), server_default='true', nullable=False))
    op.add_column('ops_stage_trace_logs', sa.Column('queue_validation_passed', sa.Boolean(), server_default='true', nullable=False))
    op.add_column('ops_stage_trace_logs', sa.Column('start_time', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False))
    op.add_column('ops_stage_trace_logs', sa.Column('end_time', sa.TIMESTAMP(timezone=True), nullable=True))
    op.add_column('ops_stage_trace_logs', sa.Column('override_reason', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('ops_stage_trace_logs', 'override_reason')
    op.drop_column('ops_stage_trace_logs', 'end_time')
    op.drop_column('ops_stage_trace_logs', 'start_time')
    op.drop_column('ops_stage_trace_logs', 'queue_validation_passed')
    op.drop_column('ops_stage_trace_logs', 'unit_validation_passed')
    op.drop_column('ops_stage_trace_logs', 'stage_status')
    op.drop_column('ops_stage_trace_logs', 'oid')

    op.drop_column('ops_work_order_items', 'hold_reason')
    op.drop_column('ops_work_order_items', 'is_held')
    op.drop_index(op.f('ix_ops_work_order_items_oid'), table_name='ops_work_order_items')
    op.drop_column('ops_work_order_items', 'oid')

    op.drop_index(op.f('ix_ops_work_orders_work_order_number'), table_name='ops_work_orders')
    op.drop_column('ops_work_orders', 'work_order_number')
