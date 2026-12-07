"""create ops_dispenser_jobs and ops_dispenser_job_steps tables

Revision ID: p2k3l4m5n6o7
Revises: o1j2k3l4m5n6
Create Date: 2026-08-18 21:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = 'p2k3l4m5n6o7'
down_revision: Union[str, Sequence[str], None] = 'o1j2k3l4m5n6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    if 'ops_dispenser_jobs' not in inspector.get_table_names():
        op.create_table(
            'ops_dispenser_jobs',
            sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column('work_order_item_id', postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column('oid', sa.String(length=50), nullable=False),
            sa.Column('device_id', sa.String(length=50), nullable=False, server_default='esp32_accord_01'),
            sa.Column('status', sa.String(length=30), nullable=False, server_default='QUEUED'),
            sa.Column('total_dispense_ml', sa.Numeric(precision=6, scale=2), nullable=False, server_default='0.00'),
            sa.Column('error_message', sa.Text(), nullable=True),
            sa.Column('started_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
            sa.Column('completed_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
            sa.ForeignKeyConstraint(['work_order_item_id'], ['ops_work_order_items.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index(op.f('ix_ops_dispenser_jobs_work_order_item_id'), 'ops_dispenser_jobs', ['work_order_item_id'], unique=False)
        op.create_index(op.f('ix_ops_dispenser_jobs_oid'), 'ops_dispenser_jobs', ['oid'], unique=False)
        op.create_index(op.f('ix_ops_dispenser_jobs_status'), 'ops_dispenser_jobs', ['status'], unique=False)

    if 'ops_dispenser_job_steps' not in inspector.get_table_names():
        op.create_table(
            'ops_dispenser_job_steps',
            sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column('job_id', postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column('step_index', sa.Integer(), nullable=False),
            sa.Column('action_type', sa.String(length=50), nullable=False),
            sa.Column('slot_number', sa.Integer(), nullable=True),
            sa.Column('accord_id', sa.String(length=50), nullable=True),
            sa.Column('accord_name', sa.String(length=100), nullable=True),
            sa.Column('requested_ml', sa.Numeric(precision=6, scale=2), nullable=False, server_default='0.00'),
            sa.Column('calculated_offset_mm', sa.Numeric(precision=6, scale=2), nullable=False, server_default='12.00'),
            sa.Column('status', sa.String(length=30), nullable=False, server_default='PENDING'),
            sa.Column('error_message', sa.Text(), nullable=True),
            sa.Column('started_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
            sa.Column('completed_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
            sa.ForeignKeyConstraint(['job_id'], ['ops_dispenser_jobs.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index(op.f('ix_ops_dispenser_job_steps_job_id'), 'ops_dispenser_job_steps', ['job_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_ops_dispenser_job_steps_job_id'), table_name='ops_dispenser_job_steps')
    op.drop_table('ops_dispenser_job_steps')
    op.drop_index(op.f('ix_ops_dispenser_jobs_status'), table_name='ops_dispenser_jobs')
    op.drop_index(op.f('ix_ops_dispenser_jobs_oid'), table_name='ops_dispenser_jobs')
    op.drop_index(op.f('ix_ops_dispenser_jobs_work_order_item_id'), table_name='ops_dispenser_jobs')
    op.drop_table('ops_dispenser_jobs')
