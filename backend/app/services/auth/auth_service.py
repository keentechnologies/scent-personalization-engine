from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.constants.roles import UserRole
from app.core.auth.jwt_security import create_access_token
from app.core.auth.ops_security import verify_password
from app.models.user import User
from app.services.auth.role_service import assign_role

PROMO_ALLOWED_ROLES = (
    UserRole.ADMIN,
    UserRole.PROMO_ADMIN,
    UserRole.OPS_ADMIN,
)


def get_user_by_phone(
    db: Session,
    phone_number: str,
) -> User | None:
    return (
        db.query(User)
        .filter(User.phone_number == phone_number)
        .first()
    )


def get_user_by_identifier(
    db: Session,
    identifier: str,
) -> User | None:
    """Finds a user by case-insensitive email or exact phone number."""
    normalized = identifier.strip()
    if not normalized:
        return None
    return (
        db.query(User)
        .filter(
            or_(
                func.lower(User.email) == normalized.lower(),
                User.phone_number == normalized,
            )
        )
        .first()
    )


def create_user(
    db: Session,
    phone_number: str,
    initial_role: UserRole = UserRole.CUSTOMER,
) -> User:
    user = User(
        phone_number=phone_number,
        is_verified=True,
        is_active=True,
    )
    db.add(user)
    db.flush()
    assign_role(db, user, initial_role)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(
    db: Session,
    phone_number: str,
):
    """Authenticates a storefront customer (or pre-registered affiliate) via mobile OTP."""
    user = get_user_by_phone(db, phone_number)

    if user:
        if user.is_deleted or not user.is_active:
            raise PermissionError("User account is inactive or deleted.")

        changed = False
        if not user.is_verified:
            user.is_verified = True
            changed = True
        if not user.has_role(UserRole.CUSTOMER):
            assign_role(db, user, UserRole.CUSTOMER)
            changed = True

        if changed:
            db.commit()
            db.refresh(user)
    else:
        user = create_user(db, phone_number, UserRole.CUSTOMER)

    access_token = create_access_token({
        "sub": str(user.id),
        "roles": user.roles or [UserRole.CUSTOMER.value],
        "auth_method": "otp",
    })

    return {
        "access_token": access_token,
        "user": user,
    }


def authenticate_promo_user(
    db: Session,
    identifier: str,
    password: str,
) -> dict | None:
    """Authenticates a Promotions Portal user via email or mobile + password."""
    user = get_user_by_identifier(db, identifier)
    if not user:
        return None

    if user.is_deleted or not user.is_active:
        raise PermissionError("User account is inactive or deleted.")

    if not user.password_hash or not verify_password(password, user.password_hash):
        return None

    if not user.has_any_role(PROMO_ALLOWED_ROLES):
        raise PermissionError("Insufficient permissions for Promotions Portal.")

    access_token = create_access_token({
        "sub": str(user.id),
        "roles": user.roles,
        "auth_method": "password",
    })

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user,
    }
