"""add_coupon_usage_limit_constraints

Revision ID: a3v4w5x6y7z8
Revises: z2u3v4w5x6y7
Create Date: 2026-12-06 20:01:00.000000

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'a3v4w5x6y7z8'
down_revision = 'z2u3v4w5x6y7'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("UPDATE coupons SET per_user_limit = 1 WHERE per_user_limit IS NULL OR per_user_limit < 1")
    op.execute(
        """
        UPDATE coupons
        SET total_usage_limit = per_user_limit
        WHERE total_usage_limit IS NOT NULL AND total_usage_limit < per_user_limit
        """
    )
    op.create_check_constraint(
        'ck_coupons_positive_per_user_limit',
        'coupons',
        'per_user_limit >= 1',
    )
    op.create_check_constraint(
        'ck_coupons_total_gte_per_user',
        'coupons',
        '(total_usage_limit IS NULL) OR (total_usage_limit >= per_user_limit)',
    )


def downgrade():
    op.drop_constraint('ck_coupons_total_gte_per_user', 'coupons', type_='check')
    op.drop_constraint('ck_coupons_positive_per_user_limit', 'coupons', type_='check')
