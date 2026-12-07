"""centralize_roles_and_promo_auth

Revision ID: b4w5x6y7z8a9
Revises: a3v4w5x6y7z8
Create Date: 2026-12-06 23:55:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = 'b4w5x6y7z8a9'
down_revision = 'a3v4w5x6y7z8'
branch_labels = None
depends_on = None


def upgrade():
    # 1. Create normalized roles and user_roles tables
    op.create_table(
        'roles',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('code', sa.String(length=50), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_roles_code', 'roles', ['code'], unique=True)

    op.create_table(
        'user_roles',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('role_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['role_id'], ['roles.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('user_id', 'role_id', name='uq_user_roles_user_role'),
    )
    op.create_index('ix_user_roles_user_id', 'user_roles', ['user_id'], unique=False)
    op.create_index('ix_user_roles_role_id', 'user_roles', ['role_id'], unique=False)

    # 2. Seed canonical 5 roles
    op.execute(
        """
        INSERT INTO roles (id, code, name, is_active) VALUES
            (gen_random_uuid(), 'customer', 'Customer', true),
            (gen_random_uuid(), 'affiliate', 'Affiliate Partner', true),
            (gen_random_uuid(), 'promo_admin', 'Promotions Admin', true),
            (gen_random_uuid(), 'ops_admin', 'Operations Admin', true),
            (gen_random_uuid(), 'admin', 'Super Admin', true)
        ON CONFLICT (code) DO NOTHING
        """
    )

    # 3. Migrate existing users.roles JSON arrays into user_roles (mapping legacy codes safely)
    op.execute(
        """
        INSERT INTO user_roles (id, user_id, role_id)
        SELECT
            gen_random_uuid(),
            u.id,
            r.id
        FROM users u
        CROSS JOIN LATERAL jsonb_array_elements_text(u.roles::jsonb) AS raw_role(code)
        JOIN roles r ON r.code = CASE raw_role.code
            WHEN 'influencer' THEN 'affiliate'
            WHEN 'ops' THEN 'ops_admin'
            ELSE raw_role.code
        END
        ON CONFLICT (user_id, role_id) DO NOTHING
        """
    )

    # 4. Update users table constraints (phone_number nullable, email unique, at least one identifier)
    op.alter_column('users', 'phone_number', existing_type=sa.String(length=15), nullable=True)
    op.drop_index('ix_users_email', table_name='users')
    op.create_index('ix_users_email', 'users', ['email'], unique=True)
    op.create_check_constraint(
        'ck_users_identifier_required',
        'users',
        '(phone_number IS NOT NULL) OR (email IS NOT NULL)',
    )

    # 5. Drop old JSON roles column on users
    op.drop_column('users', 'roles')


def downgrade():
    op.add_column(
        'users',
        sa.Column(
            'roles',
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[\"customer\"]'::jsonb"),
        ),
    )
    op.execute(
        """
        UPDATE users u
        SET roles = COALESCE(
            (
                SELECT jsonb_agg(r.code)
                FROM user_roles ur
                JOIN roles r ON r.id = ur.role_id
                WHERE ur.user_id = u.id
            ),
            '["customer"]'::jsonb
        )
        """
    )
    op.drop_constraint('ck_users_identifier_required', 'users', type_='check')
    op.drop_index('ix_users_email', table_name='users')
    op.create_index('ix_users_email', 'users', ['email'], unique=False)
    op.execute("DELETE FROM users WHERE phone_number IS NULL")
    op.alter_column('users', 'phone_number', existing_type=sa.String(length=15), nullable=False)

    op.drop_index('ix_user_roles_role_id', table_name='user_roles')
    op.drop_index('ix_user_roles_user_id', table_name='user_roles')
    op.drop_table('user_roles')
    op.drop_index('ix_roles_code', table_name='roles')
    op.drop_table('roles')
