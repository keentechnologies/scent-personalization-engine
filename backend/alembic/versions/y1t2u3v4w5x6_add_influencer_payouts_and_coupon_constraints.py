"""add_influencer_payouts_and_coupon_constraints

Revision ID: y1t2u3v4w5x6
Revises: x0s1t2u3v4w5
Create Date: 2026-12-06 18:35:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = 'y1t2u3v4w5x6'
down_revision = 'x0s1t2u3v4w5'
branch_labels = None
depends_on = None


def upgrade():
    # 1. Create dedicated influencer_payouts ledger table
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

    # 2. Preserve any existing paid redemptions into influencer_payouts before dropping old columns
    op.execute(
        """
        INSERT INTO influencer_payouts (id, influencer_id, amount, reference_id, notes, paid_at, created_at)
        SELECT
            gen_random_uuid(),
            influencer_id,
            commission_amount,
            payout_notes,
            'Migrated from coupon_redemptions',
            created_at,
            NOW()
        FROM coupon_redemptions
        WHERE commission_payout_status = 'paid'
          AND commission_amount > 0
          AND influencer_id IS NOT NULL
        """
    )

    # 3. Remove payout status / notes from coupon_redemptions
    op.drop_index('ix_coupon_redemptions_commission_payout_status', table_name='coupon_redemptions')
    op.drop_column('coupon_redemptions', 'payout_notes')
    op.drop_column('coupon_redemptions', 'commission_payout_status')

    # 4. Enforce table-level coupon code case-insensitive uniqueness & type consistency
    op.execute(
        """
        UPDATE coupons
        SET coupon_type = 'generic', influencer_id = NULL
        WHERE coupon_type NOT IN ('generic', 'influencer')
        """
    )
    op.execute(
        """
        UPDATE coupons
        SET influencer_id = NULL
        WHERE coupon_type = 'generic' AND influencer_id IS NOT NULL
        """
    )
    op.create_index('uq_coupons_code_lower', 'coupons', [sa.text('lower(code)')], unique=True)
    op.create_check_constraint(
        'ck_coupons_valid_type',
        'coupons',
        "coupon_type IN ('generic', 'influencer')",
    )
    op.create_check_constraint(
        'ck_coupons_generic_no_influencer',
        'coupons',
        "(coupon_type <> 'generic') OR (influencer_id IS NULL)",
    )


def downgrade():
    op.drop_constraint('ck_coupons_generic_no_influencer', 'coupons', type_='check')
    op.drop_constraint('ck_coupons_valid_type', 'coupons', type_='check')
    op.drop_index('uq_coupons_code_lower', table_name='coupons')

    op.add_column(
        'coupon_redemptions',
        sa.Column('commission_payout_status', sa.String(length=20), nullable=False, server_default='pending'),
    )
    op.add_column('coupon_redemptions', sa.Column('payout_notes', sa.String(length=255), nullable=True))
    op.create_index(
        'ix_coupon_redemptions_commission_payout_status',
        'coupon_redemptions',
        ['commission_payout_status'],
        unique=False,
    )

    op.drop_index('ix_influencer_payouts_reference_id', table_name='influencer_payouts')
    op.drop_index('ix_influencer_payouts_influencer_id', table_name='influencer_payouts')
    op.drop_table('influencer_payouts')
