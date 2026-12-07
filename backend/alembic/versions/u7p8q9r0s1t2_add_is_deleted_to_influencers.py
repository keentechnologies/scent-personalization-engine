"""add_is_deleted_to_influencers

Revision ID: u7p8q9r0s1t2
Revises: t6o7p8q9r0s1
Create Date: 2026-11-01 18:15:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'u7p8q9r0s1t2'
down_revision = 't6o7p8q9r0s1'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'influencers',
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false'))
    )


def downgrade():
    op.drop_column('influencers', 'is_deleted')
