"""drop_influencer_payouts

Revision ID: z2u3v4w5x6y7
Revises: y1t2u3v4w5x6
Create Date: 2026-12-06 19:15:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = 'z2u3v4w5x6y7'
down_revision = 'y1t2u3v4w5x6'
branch_labels = None
depends_on = None


def upgrade():
    op.drop_index('ix_influencer_payouts_reference_id', table_name='influencer_payouts')
    op.drop_index('ix_influencer_payouts_influencer_id', table_name='influencer_payouts')
    op.drop_table('influencer_payouts')


def downgrade():
    op.create_table(
        'influencer_payouts',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('influencer_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('amount', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('reference_id', sa.String(length=120), nullable=True),
        sa.Column('notes', sa.String(length=255), nullable=True),
        sa.Column('paid_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('paid_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['influencer_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['paid_by'], ['ops_user_credentials.id'], ondelete='SET NULL'),
        sa.CheckConstraint('amount > 0', name='ck_influencer_payouts_positive_amount'),
    )
    op.create_index('ix_influencer_payouts_influencer_id', 'influencer_payouts', ['influencer_id'], unique=False)
    op.create_index('ix_influencer_payouts_reference_id', 'influencer_payouts', ['reference_id'], unique=False)
