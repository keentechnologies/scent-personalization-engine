"""centralize_users_roles_and_link_influencers

Revision ID: w9r0s1t2u3v4
Revises: v8q9r0s1t2u3
Create Date: 2026-12-06 17:10:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = 'w9r0s1t2u3v4'
down_revision = 'v8q9r0s1t2u3'
branch_labels = None
depends_on = None


def upgrade():
    # 1. Extend users table for centralized identity & multi-role support
    op.add_column('users', sa.Column('name', sa.String(length=100), nullable=True))
    op.add_column('users', sa.Column('email', sa.String(length=100), nullable=True))
    op.add_column(
        'users',
        sa.Column(
            'roles',
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[\"customer\"]'::jsonb"),
        ),
    )
    op.add_column('users', sa.Column('password_hash', sa.String(length=255), nullable=True))
    op.add_column(
        'users',
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
    )
    op.add_column(
        'users',
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')),
    )
    op.create_index('ix_users_email', 'users', ['email'], unique=False)

    # 2. Link influencers to centralized users.id
    op.add_column(
        'influencers',
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_index('ix_influencers_user_id', 'influencers', ['user_id'], unique=True)
    op.create_foreign_key(
        'fk_influencers_user_id_users',
        'influencers',
        'users',
        ['user_id'],
        ['id'],
        ondelete='CASCADE',
    )

    # 3. Backfill existing influencers -> users (match phone, add 'influencer' role, or create user)
    op.execute(
        """
        UPDATE users u
        SET
            roles = CASE
                WHEN u.roles @> '["influencer"]'::jsonb THEN u.roles
                ELSE u.roles || '["influencer"]'::jsonb
            END,
            name = COALESCE(u.name, i.name),
            email = COALESCE(u.email, i.email)
        FROM influencers i
        WHERE u.phone_number = i.phone
        """
    )
    op.execute(
        """
        INSERT INTO users (id, phone_number, name, email, roles, is_verified, is_active, is_deleted)
        SELECT gen_random_uuid(), i.phone, i.name, i.email, '["influencer"]'::jsonb, true, i.is_active, i.is_deleted
        FROM influencers i
        LEFT JOIN users u ON u.phone_number = i.phone
        WHERE u.id IS NULL
        """
    )
    op.execute(
        """
        UPDATE influencers i
        SET user_id = u.id
        FROM users u
        WHERE u.phone_number = i.phone AND i.user_id IS NULL
        """
    )


def downgrade():
    op.drop_constraint('fk_influencers_user_id_users', 'influencers', type_='foreignkey')
    op.drop_index('ix_influencers_user_id', table_name='influencers')
    op.drop_column('influencers', 'user_id')

    op.drop_index('ix_users_email', table_name='users')
    op.drop_column('users', 'is_deleted')
    op.drop_column('users', 'is_active')
    op.drop_column('users', 'password_hash')
    op.drop_column('users', 'roles')
    op.drop_column('users', 'email')
    op.drop_column('users', 'name')
