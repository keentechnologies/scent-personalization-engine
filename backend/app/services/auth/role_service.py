from sqlalchemy.orm import Session

from app.constants.roles import ROLE_DISPLAY_NAMES, UserRole
from app.models.user import Role, User, UserRoleMapping


def _normalize_role_code(role: UserRole | str) -> str:
    return role.value if isinstance(role, UserRole) else str(role)


def ensure_roles_seeded(db: Session) -> dict[str, Role]:
    """Ensures all canonical application roles exist in the `roles` table."""
    existing_roles = {role.code: role for role in db.query(Role).all()}
    added = False

    for role_enum, display_name in ROLE_DISPLAY_NAMES.items():
        if role_enum.value not in existing_roles:
            role_row = Role(
                code=role_enum.value,
                name=display_name,
                is_active=True,
            )
            db.add(role_row)
            existing_roles[role_enum.value] = role_row
            added = True

    if added:
        db.flush()

    return existing_roles


def get_or_create_role(db: Session, role: UserRole | str) -> Role:
    """Fetches a Role by code, seeding canonical roles on demand if missing."""
    code = _normalize_role_code(role)
    role_row = db.query(Role).filter(Role.code == code).first()
    if role_row:
        return role_row

    if code in ROLE_DISPLAY_NAMES_BY_CODE:
        role_row = Role(
            code=code,
            name=ROLE_DISPLAY_NAMES_BY_CODE[code],
            is_active=True,
        )
        db.add(role_row)
        db.flush()
        return role_row

    raise ValueError(f"Unknown role code: {code}")


ROLE_DISPLAY_NAMES_BY_CODE: dict[str, str] = {
    role_enum.value: display_name for role_enum, display_name in ROLE_DISPLAY_NAMES.items()
}


def assign_role(db: Session, user: User, role: UserRole | str) -> UserRoleMapping:
    """Assigns a role to a user idempotently via `user_roles`."""
    role_row = get_or_create_role(db, role)
    existing = (
        db.query(UserRoleMapping)
        .filter(
            UserRoleMapping.user_id == user.id,
            UserRoleMapping.role_id == role_row.id,
        )
        .first()
    )
    if existing:
        return existing

    mapping = UserRoleMapping(user_id=user.id, role_id=role_row.id)
    db.add(mapping)
    db.flush()
    db.refresh(user, ["role_links"])
    return mapping


def remove_role(db: Session, user: User, role: UserRole | str) -> bool:
    """Removes a role assignment from a user if present."""
    code = _normalize_role_code(role)
    role_row = db.query(Role).filter(Role.code == code).first()
    if not role_row:
        return False

    deleted_count = (
        db.query(UserRoleMapping)
        .filter(
            UserRoleMapping.user_id == user.id,
            UserRoleMapping.role_id == role_row.id,
        )
        .delete(synchronize_session=False)
    )
    if deleted_count:
        db.flush()
        db.refresh(user, ["role_links"])
        return True
    return False
