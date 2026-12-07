"""Add AI audit trace and UI recommendation columns

Revision ID: r4m5n6o7p8q9
Revises: q3l4m5n6o7p8
Create Date: 2026-10-04 18:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = 'r4m5n6o7p8q9'
down_revision: Union[str, Sequence[str], None] = 'q3l4m5n6o7p8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    # 1. Update final_user_recommendation
    fur_cols = [c['name'] for c in inspector.get_columns('final_user_recommendation')]
    if 'user_id' not in fur_cols:
        op.add_column('final_user_recommendation', sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True))
        op.create_foreign_key(
            'final_user_recommendation_user_id_fkey',
            'final_user_recommendation',
            'users',
            ['user_id'],
            ['id'],
            ondelete='CASCADE',
        )

    if 'audit_trace' not in fur_cols:
        op.add_column('final_user_recommendation', sa.Column('audit_trace', postgresql.JSONB(), nullable=True))

    if 'pipeline_version' not in fur_cols:
        op.add_column('final_user_recommendation', sa.Column('pipeline_version', sa.String(50), server_default='v3_langgraph', nullable=True))

    # 2. Update pre_cart_items
    pci_cols = [c['name'] for c in inspector.get_columns('pre_cart_items')]
    if 'visual_family_id' not in pci_cols:
        op.add_column('pre_cart_items', sa.Column('visual_family_id', sa.String(50), nullable=True))

    if 'image_url' not in pci_cols:
        op.add_column('pre_cart_items', sa.Column('image_url', sa.String(255), nullable=True))

    if 'match_score' not in pci_cols:
        op.add_column('pre_cart_items', sa.Column('match_score', sa.SmallInteger(), nullable=True))

    if 'fragrance_family' not in pci_cols:
        op.add_column('pre_cart_items', sa.Column('fragrance_family', sa.String(100), nullable=True))

    if 'personality_tags' not in pci_cols:
        op.add_column('pre_cart_items', sa.Column('personality_tags', postgresql.JSONB(), nullable=True))

    if 'accord_1_role' not in pci_cols:
        op.add_column('pre_cart_items', sa.Column('accord_1_role', sa.String(50), nullable=True))

    if 'accord_2_role' not in pci_cols:
        op.add_column('pre_cart_items', sa.Column('accord_2_role', sa.String(50), nullable=True))

    if 'accord_3_role' not in pci_cols:
        op.add_column('pre_cart_items', sa.Column('accord_3_role', sa.String(50), nullable=True))


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    pci_cols = [c['name'] for c in inspector.get_columns('pre_cart_items')]
    for col in [
        'accord_3_role',
        'accord_2_role',
        'accord_1_role',
        'personality_tags',
        'fragrance_family',
        'match_score',
        'image_url',
        'visual_family_id',
    ]:
        if col in pci_cols:
            op.drop_column('pre_cart_items', col)

    fur_cols = [c['name'] for c in inspector.get_columns('final_user_recommendation')]
    if 'pipeline_version' in fur_cols:
        op.drop_column('final_user_recommendation', 'pipeline_version')
    if 'audit_trace' in fur_cols:
        op.drop_column('final_user_recommendation', 'audit_trace')
    if 'user_id' in fur_cols:
        op.drop_constraint('final_user_recommendation_user_id_fkey', 'final_user_recommendation', type_='foreignkey')
        op.drop_column('final_user_recommendation', 'user_id')
