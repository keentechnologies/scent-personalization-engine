"""Create discount management tables and add order discount columns

Revision ID: s5n6o7p8q9r0
Revises: r4m5n6o7p8q9
Create Date: 2026-11-01 14:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from uuid6 import uuid7


revision: str = 's5n6o7p8q9r0'
down_revision: Union[str, Sequence[str], None] = 'r4m5n6o7p8q9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()

    # 1. Create influencers table
    if 'influencers' not in tables:
        op.create_table(
            'influencers',
            sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column('name', sa.String(100), nullable=False),
            sa.Column('phone', sa.String(15), nullable=False, unique=True),
            sa.Column('email', sa.String(100), nullable=True),
            sa.Column('payout_details', sa.Text(), nullable=True),
            sa.Column('commission_type', sa.String(20), nullable=False, server_default='flat'),
            sa.Column('commission_value', sa.Numeric(10, 2), nullable=False, server_default='0.00'),
            sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
            sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
            sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        )
        op.create_index('ix_influencers_phone', 'influencers', ['phone'])

    # 2. Create coupons table
    if 'coupons' not in tables:
        op.create_table(
            'coupons',
            sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column('code', sa.String(50), nullable=False, unique=True),
            sa.Column('description', sa.String(255), nullable=True),
            sa.Column('coupon_type', sa.String(30), nullable=False, server_default='generic'),
            sa.Column('discount_type', sa.String(20), nullable=False, server_default='percentage'),
            sa.Column('discount_value', sa.Numeric(10, 2), nullable=False, server_default='0.00'),
            sa.Column('max_discount_cap', sa.Numeric(10, 2), nullable=True),
            sa.Column('min_order_value', sa.Numeric(10, 2), nullable=False, server_default='0.00'),
            sa.Column('min_quantity', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('bogo_config', postgresql.JSONB(), nullable=True),
            sa.Column('influencer_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('influencers.id', ondelete='SET NULL'), nullable=True),
            sa.Column('assigned_user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=True),
            sa.Column('total_usage_limit', sa.Integer(), nullable=True),
            sa.Column('per_user_limit', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('usage_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('start_date', postgresql.TIMESTAMP(timezone=True), nullable=True),
            sa.Column('expiry_date', postgresql.TIMESTAMP(timezone=True), nullable=True),
            sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
            sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
            sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        )
        op.create_index('ix_coupons_code', 'coupons', ['code'])
        op.create_index('ix_coupons_coupon_type', 'coupons', ['coupon_type'])
        op.create_index('ix_coupons_influencer_id', 'coupons', ['influencer_id'])
        op.create_index('ix_coupons_assigned_user_id', 'coupons', ['assigned_user_id'])
        op.create_index('ix_coupons_is_active', 'coupons', ['is_active'])

    # 3. Add discount columns to orders table
    if 'orders' in tables:
        order_cols = [c['name'] for c in inspector.get_columns('orders')]
        if 'discount_amount' not in order_cols:
            op.add_column('orders', sa.Column('discount_amount', sa.Numeric(10, 2), nullable=False, server_default='0.00'))
        if 'coupon_id' not in order_cols:
            op.add_column('orders', sa.Column('coupon_id', postgresql.UUID(as_uuid=True), nullable=True))
            op.create_foreign_key(
                'fk_orders_coupon_id_coupons',
                'orders',
                'coupons',
                ['coupon_id'],
                ['id'],
                ondelete='SET NULL',
            )
        if 'coupon_code' not in order_cols:
            op.add_column('orders', sa.Column('coupon_code', sa.String(50), nullable=True))

    # 4. Create coupon_redemptions table
    if 'coupon_redemptions' not in tables:
        op.create_table(
            'coupon_redemptions',
            sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column('coupon_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('coupons.id', ondelete='CASCADE'), nullable=False),
            sa.Column('order_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('orders.id', ondelete='CASCADE'), nullable=False),
            sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
            sa.Column('order_subtotal', sa.Numeric(10, 2), nullable=False),
            sa.Column('discount_amount', sa.Numeric(10, 2), nullable=False),
            sa.Column('influencer_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('influencers.id', ondelete='SET NULL'), nullable=True),
            sa.Column('commission_amount', sa.Numeric(10, 2), nullable=False, server_default='0.00'),
            sa.Column('commission_payout_status', sa.String(20), nullable=False, server_default='pending'),
            sa.Column('payout_notes', sa.String(255), nullable=True),
            sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        )
        op.create_index('ix_coupon_redemptions_coupon_id', 'coupon_redemptions', ['coupon_id'])
        op.create_index('ix_coupon_redemptions_order_id', 'coupon_redemptions', ['order_id'])
        op.create_index('ix_coupon_redemptions_user_id', 'coupon_redemptions', ['user_id'])
        op.create_index('ix_coupon_redemptions_influencer_id', 'coupon_redemptions', ['influencer_id'])
        op.create_index('ix_coupon_redemptions_commission_payout_status', 'coupon_redemptions', ['commission_payout_status'])

    # 5. Create behavioral_campaign_rules table
    if 'behavioral_campaign_rules' not in tables:
        rules_table = op.create_table(
            'behavioral_campaign_rules',
            sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column('name', sa.String(100), nullable=False),
            sa.Column('trigger_type', sa.String(50), nullable=False, unique=True),
            sa.Column('delay_hours', sa.Integer(), nullable=False, server_default='24'),
            sa.Column('discount_type', sa.String(20), nullable=False, server_default='percentage'),
            sa.Column('discount_value', sa.Numeric(10, 2), nullable=False, server_default='10.00'),
            sa.Column('max_discount_cap', sa.Numeric(10, 2), nullable=True),
            sa.Column('min_order_value', sa.Numeric(10, 2), nullable=False, server_default='0.00'),
            sa.Column('voucher_validity_hours', sa.Integer(), nullable=False, server_default='48'),
            sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
            sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
            sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        )
        op.create_index('ix_behavioral_campaign_rules_trigger_type', 'behavioral_campaign_rules', ['trigger_type'])

        # Seed initial standard behavioral templates
        op.bulk_insert(
            rules_table,
            [
                {
                    'id': str(uuid7()),
                    'name': 'Incomplete Quiz Incentive',
                    'trigger_type': 'quiz_incomplete',
                    'delay_hours': 24,
                    'discount_type': 'percentage',
                    'discount_value': 10.00,
                    'max_discount_cap': 300.00,
                    'min_order_value': 0.00,
                    'voucher_validity_hours': 48,
                    'is_active': True,
                },
                {
                    'id': str(uuid7()),
                    'name': 'Quiz Completed First Order Win',
                    'trigger_type': 'quiz_complete_no_order',
                    'delay_hours': 24,
                    'discount_type': 'flat',
                    'discount_value': 200.00,
                    'max_discount_cap': None,
                    'min_order_value': 1000.00,
                    'voucher_validity_hours': 48,
                    'is_active': True,
                },
                {
                    'id': str(uuid7()),
                    'name': 'Cart Abandonment Recovery',
                    'trigger_type': 'cart_abandoned',
                    'delay_hours': 2,
                    'discount_type': 'percentage',
                    'discount_value': 15.00,
                    'max_discount_cap': 500.00,
                    'min_order_value': 0.00,
                    'voucher_validity_hours': 48,
                    'is_active': True,
                },
            ]
        )

    # 6. Create triggered_discounts_queue table
    if 'triggered_discounts_queue' not in tables:
        op.create_table(
            'triggered_discounts_queue',
            sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column('campaign_rule_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('behavioral_campaign_rules.id', ondelete='CASCADE'), nullable=False),
            sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
            sa.Column('coupon_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('coupons.id', ondelete='CASCADE'), nullable=False),
            sa.Column('generated_code', sa.String(50), nullable=False),
            sa.Column('status', sa.String(30), nullable=False, server_default='ready_to_send'),
            sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        )
        op.create_index('ix_triggered_discounts_queue_campaign_rule_id', 'triggered_discounts_queue', ['campaign_rule_id'])
        op.create_index('ix_triggered_discounts_queue_user_id', 'triggered_discounts_queue', ['user_id'])
        op.create_index('ix_triggered_discounts_queue_coupon_id', 'triggered_discounts_queue', ['coupon_id'])
        op.create_index('ix_triggered_discounts_queue_generated_code', 'triggered_discounts_queue', ['generated_code'])
        op.create_index('ix_triggered_discounts_queue_status', 'triggered_discounts_queue', ['status'])


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()

    if 'triggered_discounts_queue' in tables:
        op.drop_table('triggered_discounts_queue')
    if 'behavioral_campaign_rules' in tables:
        op.drop_table('behavioral_campaign_rules')
    if 'coupon_redemptions' in tables:
        op.drop_table('coupon_redemptions')
    if 'orders' in tables:
        order_cols = [c['name'] for c in inspector.get_columns('orders')]
        if 'coupon_id' in order_cols:
            op.drop_constraint('fk_orders_coupon_id_coupons', 'orders', type_='foreignkey')
            op.drop_column('orders', 'coupon_id')
        if 'coupon_code' in order_cols:
            op.drop_column('orders', 'coupon_code')
        if 'discount_amount' in order_cols:
            op.drop_column('orders', 'discount_amount')
    if 'coupons' in tables:
        op.drop_table('coupons')
    if 'influencers' in tables:
        op.drop_table('influencers')
