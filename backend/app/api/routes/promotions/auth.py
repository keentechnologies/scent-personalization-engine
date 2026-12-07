from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.constants.roles import UserRole
from app.core.dependencies import get_db, require_roles
from app.models.user import User
from app.schemas.auth.promotions import (
    PromoAuthResponse,
    PromoLoginRequest,
    PromoUserResponse,
)
from app.services.auth.auth_service import authenticate_promo_user

router = APIRouter(
    prefix="/api/promotions/auth",
    tags=["promotions-auth"],
)


@router.post("/login", response_model=PromoAuthResponse)
def login_promotions_portal(
    payload: PromoLoginRequest,
    db: Session = Depends(get_db),
):
    """Authenticates Promotions Portal admins and operators using email or phone + password."""
    try:
        auth_result = authenticate_promo_user(db, payload.identifier, payload.password)
    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )

    if not auth_result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email/mobile or password",
        )

    return PromoAuthResponse(
        access_token=auth_result["access_token"],
        token_type=auth_result["token_type"],
        user=auth_result["user"],
    )


@router.get("/me", response_model=PromoUserResponse)
def get_promotions_me(
    current_user: User = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.PROMO_ADMIN,
            UserRole.OPS_ADMIN,
            require_password_auth=True,
        )
    ),
):
    """Returns the currently authenticated Promotions Portal user profile."""
    return current_user
