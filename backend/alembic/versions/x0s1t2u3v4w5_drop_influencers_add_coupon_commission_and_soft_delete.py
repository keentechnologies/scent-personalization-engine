"""drop_influencers_add_coupon_commission_and_soft_delete

Revision ID: x0s1t2u3v4w5
Revises: w9r0s1t2u3v4
Create Date: 2026-12-06 18:25:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = 'x0s1t2u3v4w5'
down_revision = 'w9r0s1t2u3v4'
branch_labels = None
depends_on = None


def upgrade():
    # 1. Add per-coupon commission fields + soft-delete flag on coupons
    op.add_column('coupons', sa.Column('commission_type', sa.String(length=20), nullable=True))
    op.add_column('coupons', sa.Column('commission_value', sa.Numeric(precision=10, scale=2), nullable=True))
    op.add_column(
        'coupons',
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')),
    )
    op.create_index('ix_coupons_is_deleted', 'coupons', ['is_deleted'], unique=False)

    # 2. Migrate commission rules + influencer user_id onto coupons & coupon_redemptions
    op.execute(
        """
        UPDATE coupons c
        SET
            commission_type = COALESCE(c.commission_type, i.commission_type),
            commission_value = COALESCE(c.commission_value, i.commission_value)
        FROM influencers i
        WHERE c.influencer_id = i.id
        """
    )

    op.drop_constraint('coupons_influencer_id_fkey', 'coupons', type_='foreignkey')
    op.drop_constraint('coupon_redemptions_influencer_id_fkey', 'coupon_redemptions', type_='foreignkey')

    op.execute(
        """
        UPDATE coupons c
        SET influencer_id = i.user_id
        FROM influencers i
        WHERE c.influencer_id = i.id AND i.user_id IS NOT NULL
        """
    )
    op.execute(
        """
        UPDATE coupon_redemptions cr
        SET influencer_id = i.user_id
        FROM influencers i
        WHERE cr.influencer_id = i.id AND i.user_id IS NOT NULL
        """
    )

    op.create_foreign_key(
        'coupons_influencer_id_fkey',
        'coupons',
        'users',
        ['influencer_id'],
        ['id'],
        ondelete='SET NULL',
    )
    op.create_foreign_key(
        'coupon_redemptions_influencer_id_fkey',
        'coupon_redemptions',
        'users',
        ['influencer_id'],
        ['id'],
        ondelete='SET NULL',
    )

    # 3. Drop unused assigned_user_id from coupons & drop redundant influencers table
    op.drop_index('ix_coupons_assigned_user_id', table_name='coupons')
    op.drop_column('coupons', 'assigned_user_id')

    op.drop_index('ix_influencers_user_id', table_name='influencers')
    op.drop_index('ix_influencers_phone', table_name='influencers')
    op.drop_table('influencers')


def downgrade():
    op.create_table(
        'influencers',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('phone', sa.String(length=15), nullable=False),
        sa.Column('email', sa.String(length=100), nullable=True),
        sa.Column('payout_details', sa.Text(), nullable=True),
        sa.Column('commission_type', sa.String(length=20), nullable=False, server_default='flat'),
        sa.Column('commission_value', sa.Numeric(precision=10, scale=2), nullable=False, server_default='0.0'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_influencers_phone', 'influencers', ['phone'], unique=True)
    op.create_index('ix_influencers_user_id', 'influencers', ['user_id'], unique=True)

    op.add_column('coupons', sa.Column('assigned_user_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.create_index('ix_coupons_assigned_user_id', 'coupons', ['assigned_user_id'], unique=False)
    op.create_foreign_key(
        'coupons_assigned_user_id_fkey',
        'coupons',
        'users',
        ['assigned_user_id'],
        ['id'],
        ondelete='CASCADE',
    )

    op.drop_constraint('coupon_redemptions_influencer_id_fkey', 'coupon_redemptions', type_='foreignkey')
    op.drop_constraint('coupons_influencer_id_fkey', 'coupons', type_='foreignkey')
    op.create_foreign_key(
        'coupons_influencer_id_fkey',
        'coupons',
        'influencers',
        ['influencer_id'],
        ['id'],
        ondelete='SET NULL',
    )
    op.create_foreign_key(
        'coupon_redemptions_influencer_id_fkey',
        'coupon_redemptions',
        'influencers',
        ['influencer_id'],
        ['id'],
        ondelete='SET NULL',
    )

    op.drop_index('ix_coupons_is_deleted', table_name='coupons')
    op.drop_column('coupons', 'is_deleted')
    op.drop_column('coupons', 'commission_value')
    op.drop_column('coupons', 'commission_type')
