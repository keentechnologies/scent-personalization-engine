"""add dispenser audit and operator tracking columns

Revision ID: q3l4m5n6o7p8
Revises: p2k3l4m5n6o7
Create Date: 2026-09-21 21:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = 'q3l4m5n6o7p8'
down_revision: Union[str, Sequence[str], None] = 'p2k3l4m5n6o7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    job_cols = [c['name'] for c in inspector.get_columns('ops_dispenser_jobs')]
    if 'operator_user_id' not in job_cols:
        op.add_column('ops_dispenser_jobs', sa.Column('operator_user_id', postgresql.UUID(as_uuid=True), nullable=True))
        op.create_foreign_key(
            'ops_dispenser_jobs_operator_user_id_fkey',
            'ops_dispenser_jobs',
            'ops_user_credentials',
            ['operator_user_id'],
            ['id'],
            ondelete='SET NULL'
        )
    if 'operator_username' not in job_cols:
        op.add_column('ops_dispenser_jobs', sa.Column('operator_username', sa.String(length=50), nullable=True))
    if 'operator_full_name' not in job_cols:
        op.add_column('ops_dispenser_jobs', sa.Column('operator_full_name', sa.String(length=100), nullable=True))

    step_cols = [c['name'] for c in inspector.get_columns('ops_dispenser_job_steps')]
    if 'command_id' not in step_cols:
        op.add_column('ops_dispenser_job_steps', sa.Column('command_id', sa.String(length=50), nullable=True))
    if 'pre_dispense_volume_ml' not in step_cols:
        op.add_column('ops_dispenser_job_steps', sa.Column('pre_dispense_volume_ml', sa.Numeric(precision=6, scale=2), nullable=True))
    if 'post_dispense_volume_ml' not in step_cols:
        op.add_column('ops_dispenser_job_steps', sa.Column('post_dispense_volume_ml', sa.Numeric(precision=6, scale=2), nullable=True))
    if 'dispensed_ml' not in step_cols:
        op.add_column('ops_dispenser_job_steps', sa.Column('dispensed_ml', sa.Numeric(precision=6, scale=2), nullable=True))
    if 'duration_seconds' not in step_cols:
        op.add_column('ops_dispenser_job_steps', sa.Column('duration_seconds', sa.Numeric(precision=6, scale=2), nullable=True))


def downgrade() -> None:
    op.drop_column('ops_dispenser_job_steps', 'duration_seconds')
    op.drop_column('ops_dispenser_job_steps', 'dispensed_ml')
    op.drop_column('ops_dispenser_job_steps', 'post_dispense_volume_ml')
    op.drop_column('ops_dispenser_job_steps', 'pre_dispense_volume_ml')
    op.drop_column('ops_dispenser_job_steps', 'command_id')
    op.drop_constraint('ops_dispenser_jobs_operator_user_id_fkey', 'ops_dispenser_jobs', type_='foreignkey')
    op.drop_column('ops_dispenser_jobs', 'operator_full_name')
    op.drop_column('ops_dispenser_jobs', 'operator_username')
    op.drop_column('ops_dispenser_jobs', 'operator_user_id')
