from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.constants.roles import UserRole
from app.core.dependencies import get_db, require_roles
from app.models.user import User
from app.schemas.discounts import (
    CouponCreateRequest,
    CouponResponse,
    CouponUpdateRequest,
    InfluencerCreateRequest,
    InfluencerResponse,
    InfluencerUpdateRequest,
)
from app.services.discounts import (
    DiscountServiceError,
    archive_ops_coupon,
    create_ops_coupon,
    create_ops_influencer,
    delete_ops_influencer,
    get_ops_coupon,
    list_ops_coupons,
    list_ops_influencers,
    restore_ops_coupon,
    toggle_ops_coupon,
    toggle_ops_influencer,
    update_ops_coupon,
    update_ops_influencer,
)

router = APIRouter(
    prefix="/api/promotions/discounts",
    tags=["Promotions - Discounts & Affiliates"],
)

PROMO_VIEW_GUARD = require_roles(
    UserRole.ADMIN,
    UserRole.PROMO_ADMIN,
    UserRole.OPS_ADMIN,
    require_password_auth=True,
)
PROMO_WRITE_GUARD = require_roles(
    UserRole.ADMIN,
    UserRole.PROMO_ADMIN,
    require_password_auth=True,
)


def _execute(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except DiscountServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


# =====================================================================
# 1. COUPONS & PROMOTIONS CRUD
# =====================================================================

@router.get("/coupons", response_model=list[CouponResponse])
def list_coupons(
    coupon_type: str | None = None,
    is_active: bool | None = None,
    include_deleted: bool = Query(False),
    search: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(PROMO_VIEW_GUARD),
):
    return _execute(
        list_ops_coupons,
        db,
        coupon_type=coupon_type,
        is_active=is_active,
        include_deleted=include_deleted,
        search=search,
    )


@router.post("/coupons", response_model=CouponResponse, status_code=status.HTTP_201_CREATED)
def create_coupon(
    payload: CouponCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(PROMO_WRITE_GUARD),
):
    return _execute(create_ops_coupon, db, payload)


@router.get("/coupons/{id}", response_model=CouponResponse)
def get_coupon(
    id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(PROMO_VIEW_GUARD),
):
    return _execute(get_ops_coupon, db, id)


@router.patch("/coupons/{id}/toggle", response_model=CouponResponse)
def toggle_coupon_status(
    id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(PROMO_WRITE_GUARD),
):
    return _execute(toggle_ops_coupon, db, id)


@router.put("/coupons/{id}", response_model=CouponResponse)
def update_coupon(
    id: UUID,
    payload: CouponUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(PROMO_WRITE_GUARD),
):
    return _execute(update_ops_coupon, db, id, payload)


@router.delete("/coupons/{id}")
def delete_coupon(
    id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(PROMO_WRITE_GUARD),
):
    return _execute(archive_ops_coupon, db, id)


@router.patch("/coupons/{id}/restore", response_model=CouponResponse)
def restore_coupon(
    id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(PROMO_WRITE_GUARD),
):
    return _execute(restore_ops_coupon, db, id)


# =====================================================================
# 2. INFLUENCERS (BACKED DIRECTLY BY CENTRALIZED USERS TABLE)
# =====================================================================

@router.get("/influencers", response_model=list[InfluencerResponse])
def list_influencers(
    include_deleted: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(PROMO_VIEW_GUARD),
):
    return _execute(list_ops_influencers, db, include_deleted=include_deleted)


@router.patch("/influencers/{id}/toggle", response_model=InfluencerResponse)
def toggle_influencer_status(
    id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(PROMO_WRITE_GUARD),
):
    return _execute(toggle_ops_influencer, db, id)


@router.put("/influencers/{id}", response_model=InfluencerResponse)
def update_influencer(
    id: UUID,
    payload: InfluencerUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(PROMO_WRITE_GUARD),
):
    return _execute(update_ops_influencer, db, id, payload)


@router.delete("/influencers/{id}")
def delete_influencer(
    id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(PROMO_WRITE_GUARD),
):
    return _execute(delete_ops_influencer, db, id)


@router.post("/influencers", response_model=InfluencerResponse, status_code=status.HTTP_201_CREATED)
def create_influencer(
    payload: InfluencerCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(PROMO_WRITE_GUARD),
):
    return _execute(create_ops_influencer, db, payload)
