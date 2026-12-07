from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_optional_current_user
from app.models.user import User
from app.schemas.discounts import ApplyCouponRequest, ApplyCouponResponse, AvailableCouponResponse
from app.services.discounts import apply_coupon_for_cart, list_available_generic_coupons

router = APIRouter(
    prefix="/discounts",
    tags=["Discounts & Coupons (Storefront)"],
)


@router.get(
    "/available",
    response_model=list[AvailableCouponResponse],
)
def list_available_coupons(
    cart_subtotal: float = Query(0.0, ge=0.0),
    total_qty: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """Lists active generic coupons available on the cart page."""
    rows = list_available_generic_coupons(db=db, cart_subtotal=cart_subtotal, total_qty=total_qty)
    return [AvailableCouponResponse(**row) for row in rows]


@router.post(
    "/apply",
    response_model=ApplyCouponResponse,
)
def apply_coupon(
    payload: ApplyCouponRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
):
    """Validates and applies a generic or influencer coupon code from the cart."""
    result = apply_coupon_for_cart(
        db=db,
        code=payload.code,
        current_user_id=current_user.id if current_user else None,
        session_id=payload.session_id,
        items=payload.items,
    )
    return ApplyCouponResponse(**result)
