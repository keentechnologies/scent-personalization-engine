from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.pincode import (
    PincodeCheckRequest,
    PincodeCheckResponse,
    PincodeLookupResponse,
)
from app.services.pincode import (
    check_pincode_delivery,
    lookup_pincode_city_state,
)

router = APIRouter()


@router.post(
    "/check-free-delivery",
    response_model=PincodeCheckResponse,
)
async def check_free_delivery(
    payload: PincodeCheckRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return await check_pincode_delivery(
            pincode=payload.pincode,
            db=db,
            session_id=payload.session_id,
            user_id=current_user.id,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


@router.get(
    "/pincode-lookup/{pincode}",
    response_model=PincodeLookupResponse,
)
def pincode_lookup(
    pincode: str,
    db: Session = Depends(get_db),
):
    result = lookup_pincode_city_state(db=db, pincode=pincode)
    if not result:
        raise HTTPException(
            status_code=404,
            detail="Pincode mapping not found",
        )
    return result
