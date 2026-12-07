from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.models.user import User

from app.schemas.auth.storefront import (
    VerifyMSG91Request,
    AuthResponse,
)
from app.integrations.msg91 import (
    verify_msg91_access_token,
)
from app.services.auth.auth_service import (
    authenticate_user,
)

router = APIRouter(
    prefix="/auth",
    tags=["auth"],
)


@router.post(
    "/verify-msg91",
    response_model=AuthResponse,
)
async def verify_msg91(
    request: VerifyMSG91Request,
    db: Session = Depends(get_db),
):
    result = await verify_msg91_access_token(
        request.access_token
    )

    if (
        not result
        or result.get("type") != "success"
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid MSG91 token",
        )

    # Sanitize phone number to standard E.164 (+<country_code><number>)
    raw_phone = str(result["message"]).strip().lstrip("+")
    phone_number = f"+{raw_phone}"

    try:
        auth_result = authenticate_user(
            db,
            phone_number,
        )
    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )

    return {
        "jwt_token": auth_result["access_token"],
        "user_id": str(auth_result["user"].id),
        "phone_number": auth_result["user"].phone_number,
    }


@router.get("/me")
def get_me(
    current_user: User = Depends(get_current_user),
):
    return {
        "user_id": str(current_user.id),
        "phone_number": current_user.phone_number,
        "is_verified": current_user.is_verified,
    }
