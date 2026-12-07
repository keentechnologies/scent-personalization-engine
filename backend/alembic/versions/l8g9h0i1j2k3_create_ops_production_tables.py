"""create ops production master and work order tables

Revision ID: l8g9h0i1j2k3
Revises: j6e7f8g9h0i1
Create Date: 2026-07-25 19:03:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'l8g9h0i1j2k3'
down_revision: Union[str, Sequence[str], None] = 'j6e7f8g9h0i1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create ops_master_stages table
    op.create_table(
        'ops_master_stages',
        sa.Column('stage_code', sa.Integer(), nullable=False),
        sa.Column('stage_name', sa.String(length=100), nullable=False),
        sa.Column('action_button_label', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('stage_code')
    )

    # 2. Create ops_work_orders table
    op.create_table(
        'ops_work_orders',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('source_order_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('status', sa.String(length=50), server_default='in_production', nullable=False),
        sa.Column('priority', sa.Integer(), server_default='100', nullable=False),
        sa.Column('total_units_count', sa.Integer(), server_default='0', nullable=False),
        sa.Column('completed_units_count', sa.Integer(), server_default='0', nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['source_order_id'], ['orders.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('source_order_id')
    )
    op.create_index(op.f('ix_ops_work_orders_source_order_id'), 'ops_work_orders', ['source_order_id'], unique=True)
    op.create_index(op.f('ix_ops_work_orders_status'), 'ops_work_orders', ['status'], unique=False)

    # 3. Create ops_work_order_items table
    op.create_table(
        'ops_work_order_items',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('work_order_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('source_order_item_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('unit_index', sa.Integer(), server_default='1', nullable=False),
        sa.Column('current_stage_code', sa.Integer(), server_default='1', nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['work_order_id'], ['ops_work_orders.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['source_order_item_id'], ['order_items.id'], ),
        sa.ForeignKeyConstraint(['current_stage_code'], ['ops_master_stages.stage_code'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_ops_work_order_items_work_order_id'), 'ops_work_order_items', ['work_order_id'], unique=False)
    op.create_index(op.f('ix_ops_work_order_items_source_order_item_id'), 'ops_work_order_items', ['source_order_item_id'], unique=False)
    op.create_index(op.f('ix_ops_work_order_items_current_stage_code'), 'ops_work_order_items', ['current_stage_code'], unique=False)

    # 4. Create ops_stage_trace_logs table
    op.create_table(
        'ops_stage_trace_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('work_order_item_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('from_stage_code', sa.Integer(), nullable=False),
        sa.Column('to_stage_code', sa.Integer(), nullable=False),
        sa.Column('performed_by_user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['work_order_item_id'], ['ops_work_order_items.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['performed_by_user_id'], ['ops_user_credentials.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_ops_stage_trace_logs_work_order_item_id'), 'ops_stage_trace_logs', ['work_order_item_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_ops_stage_trace_logs_work_order_item_id'), table_name='ops_stage_trace_logs')
    op.drop_table('ops_stage_trace_logs')

    op.drop_index(op.f('ix_ops_work_order_items_current_stage_code'), table_name='ops_work_order_items')
    op.drop_index(op.f('ix_ops_work_order_items_source_order_item_id'), table_name='ops_work_order_items')
    op.drop_index(op.f('ix_ops_work_order_items_work_order_id'), table_name='ops_work_order_items')
    op.drop_table('ops_work_order_items')

    op.drop_index(op.f('ix_ops_work_orders_status'), table_name='ops_work_orders')
    op.drop_index(op.f('ix_ops_work_orders_source_order_id'), table_name='ops_work_orders')
    op.drop_table('ops_work_orders')

    op.drop_table('ops_master_stages')
