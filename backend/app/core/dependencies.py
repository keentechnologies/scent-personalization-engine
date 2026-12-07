from uuid import UUID
from fastapi import (
    Depends,
    HTTPException,
    status
)
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer
)
from sqlalchemy.orm import Session

from app.constants.roles import UserRole
from app.database import get_db
from app.models.user import User
from app.core.auth.jwt_security import get_user_id_from_token, verify_access_token

security = HTTPBearer()
optional_security = HTTPBearer(auto_error=False)

# Re-export get_db so any existing import from app.core.dependencies continues working
__all__ = ["get_db", "get_current_user", "get_optional_current_user", "require_roles", "security"]


def _resolve_active_user_from_token(token: str, db: Session) -> User | None:
    user_id = get_user_id_from_token(token)
    if not user_id:
        return None
    try:
        user_uuid = UUID(str(user_id))
    except (ValueError, TypeError):
        return None
    user = db.query(User).filter(User.id == user_uuid).first()
    if not user or not user.is_active or user.is_deleted:
        return None
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    user = _resolve_active_user_from_token(credentials.credentials, db)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session"
        )
    return user


def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(optional_security),
    db: Session = Depends(get_db),
) -> User | None:
    """Resolves authenticated user when a valid Bearer token is present, otherwise None."""
    if not credentials or not credentials.credentials:
        return None
    return _resolve_active_user_from_token(credentials.credentials, db)


def require_roles(*allowed_roles: UserRole, require_password_auth: bool = False):
    """Route dependency guard restricting access to users holding at least one allowed role."""
    def _role_guard(
        credentials: HTTPAuthorizationCredentials = Depends(security),
        db: Session = Depends(get_db),
    ) -> User:
        payload = verify_access_token(credentials.credentials)
        if not payload or not payload.get("sub"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired session",
            )

        try:
            user_uuid = UUID(str(payload["sub"]))
        except (ValueError, TypeError):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired session",
            )

        user = db.query(User).filter(User.id == user_uuid).first()
        if not user or not user.is_active or user.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired session",
            )

        if require_password_auth and payload.get("auth_method") != "password":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Password authentication is required for this resource.",
            )

        if not user.has_any_role(allowed_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this resource.",
            )
        return user

    return _role_guard
