"""update_price_configs_to_800_and_1200

Revision ID: t6o7p8q9r0s1
Revises: s5n6o7p8q9r0
Create Date: 2026-11-01 17:39:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 't6o7p8q9r0s1'
down_revision = 's5n6o7p8q9r0'
branch_labels = None
depends_on = None


def upgrade():
    # Update price configs to canonical rates: 50ml -> 800.00, 100ml -> 1200.00
    op.execute("UPDATE price_configs SET price = 800.00, updated_at = now() WHERE size = '50ml'")
    op.execute("UPDATE price_configs SET price = 1200.00, updated_at = now() WHERE size = '100ml'")


def downgrade():
    op.execute("UPDATE price_configs SET price = 1200.00, updated_at = now() WHERE size = '50ml'")
    op.execute("UPDATE price_configs SET price = 2000.00, updated_at = now() WHERE size = '100ml'")
