"""add_delivery_discount_to_orders

Revision ID: c5x6y7z8a9b0
Revises: b4w5x6y7z8a9
Create Date: 2026-12-08 23:15:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "c5x6y7z8a9b0"
down_revision = "b4w5x6y7z8a9"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "orders",
        sa.Column(
            "delivery_discount",
            sa.Numeric(precision=10, scale=2),
            nullable=False,
            server_default="0.00",
        ),
    )


def downgrade():
    op.drop_column("orders", "delivery_discount")
