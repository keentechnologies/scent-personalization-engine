"""add_order_number_to_orders

Revision ID: v8q9r0s1t2u3
Revises: u7p8q9r0s1t2
Create Date: 2026-12-06 14:40:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'v8q9r0s1t2u3'
down_revision = 'u7p8q9r0s1t2'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE SEQUENCE IF NOT EXISTS order_number_seq START 1")
    op.add_column('orders', sa.Column('order_number', sa.String(length=16), nullable=True))
    op.create_index('ix_orders_order_number', 'orders', ['order_number'], unique=True)


def downgrade():
    op.drop_index('ix_orders_order_number', table_name='orders')
    op.drop_column('orders', 'order_number')
    op.execute("DROP SEQUENCE IF EXISTS order_number_seq")
