import hashlib
import hmac
import os
from typing import Optional
from uuid import UUID
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.auth.jwt_security import create_access_token, verify_access_token
from app.database import get_db
from app.models.ops.user_credentials import OpsUserCredential


security = HTTPBearer()


def hash_password(password: str) -> str:
    """Hash password using PBKDF2 with HMAC SHA256 and a random salt."""
    salt = os.urandom(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
    return f"{salt.hex()}:{key.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify stored PBKDF2 password hash."""
    try:
        salt_hex, key_hex = stored_hash.split(":")
        salt = bytes.fromhex(salt_hex)
        expected_key = bytes.fromhex(key_hex)
        computed_key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
        return hmac.compare_digest(expected_key, computed_key)
    except Exception:
        return False


def get_current_ops_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> OpsUserCredential:
    token = credentials.credentials
    payload = verify_access_token(token)

    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Ops authentication token"
        )

    user_id = payload.get("sub")
    is_ops = payload.get("is_ops", False)

    if not user_id or not is_ops:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authorized for Operations access"
        )

    try:
        user_uuid = UUID(str(user_id))
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Ops user identifier"
        )

    user = db.query(OpsUserCredential).filter(
        OpsUserCredential.id == user_uuid,
        OpsUserCredential.is_active == True
    ).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Ops user account not found or deactivated"
        )

    return user


def require_ops_role(allowed_roles: list[str]):
    def role_checker(user: OpsUserCredential = Depends(get_current_ops_user)) -> OpsUserCredential:
        if user.role_code not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role_code}' does not have permission for this operation. Required: {allowed_roles}"
            )
        return user
    return role_checker
