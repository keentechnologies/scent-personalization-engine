from typing import Iterable
from uuid6 import uuid7

from sqlalchemy import Boolean, CheckConstraint, String
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.constants.roles import UserRole
from app.models.base import Base
from app.models.user.user_role import UserRoleMapping


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "(phone_number IS NOT NULL) OR (email IS NOT NULL)",
            name="ck_users_identifier_required",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid7,
    )

    phone_number: Mapped[str | None] = mapped_column(
        String(15),
        unique=True,
        nullable=True,
    )

    name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    email: Mapped[str | None] = mapped_column(
        String(100),
        unique=True,
        nullable=True,
        index=True,
    )

    # Optional hashed password for internal admin / promotions staff (no customer passwords)
    password_hash: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    is_deleted: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    created_at: Mapped[TIMESTAMP] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[TIMESTAMP] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    role_links: Mapped[list[UserRoleMapping]] = relationship(
        "UserRoleMapping",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    @property
    def roles(self) -> list[str]:
        return [link.role.code for link in (self.role_links or []) if link.role and link.role.is_active]

    def has_role(self, role: UserRole | str) -> bool:
        target = role.value if isinstance(role, UserRole) else str(role)
        return target in self.roles

    def has_any_role(self, allowed_roles: Iterable[UserRole | str]) -> bool:
        current = set(self.roles)
        targets = {r.value if isinstance(r, UserRole) else str(r) for r in allowed_roles}
        return bool(current & targets)
