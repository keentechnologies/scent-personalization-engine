from uuid import UUID
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.constants.roles import UserRole
from app.models.discounts import Coupon
from app.models.user import User
from app.services.auth.role_service import assign_role, remove_role
from app.schemas.discounts import (
    CouponCreateRequest,
    CouponResponse,
    CouponUpdateRequest,
    InfluencerCreateRequest,
    InfluencerResponse,
    InfluencerUpdateRequest,
)
from app.services.discounts.discount_service import get_influencer_performance


class DiscountServiceError(Exception):
    """Domain error carrying HTTP status code and detail message for thin route translation."""

    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def _get_influencer_user(db: Session, user_id: UUID, include_deleted: bool = False) -> User | None:
    query = db.query(User).filter(User.id == user_id)
    if not include_deleted:
        query = query.filter(User.is_deleted == False)
    user = query.first()
    if user and user.has_role(UserRole.AFFILIATE):
        return user
    return None


def _resolve_influencer_name(db: Session, influencer_id: UUID | None) -> str | None:
    if not influencer_id:
        return None
    user = db.query(User).filter(User.id == influencer_id).first()
    return (user.name or user.phone_number) if user else None


def _serialize_coupon(c: Coupon, influencer_name: str | None = None) -> CouponResponse:
    return CouponResponse(
        id=c.id,
        code=c.code,
        description=c.description,
        coupon_type=c.coupon_type,
        discount_type=c.discount_type,
        discount_value=float(c.discount_value),
        max_discount_cap=float(c.max_discount_cap) if c.max_discount_cap is not None else None,
        min_order_value=float(c.min_order_value or 0.0),
        min_quantity=c.min_quantity or 0,
        bogo_config=c.bogo_config,
        influencer_id=c.influencer_id,
        influencer_name=influencer_name,
        commission_type=c.commission_type,
        commission_value=float(c.commission_value) if c.commission_value is not None else None,
        total_usage_limit=c.total_usage_limit,
        per_user_limit=c.per_user_limit,
        usage_count=c.usage_count or 0,
        start_date=c.start_date,
        expiry_date=c.expiry_date,
        is_active=c.is_active,
        is_deleted=c.is_deleted,
        created_at=c.created_at,
        updated_at=c.updated_at,
    )


def _serialize_influencer(db: Session, user: User) -> InfluencerResponse:
    perf = get_influencer_performance(db, user.id)
    return InfluencerResponse(
        id=user.id,
        name=user.name or user.phone_number,
        phone=user.phone_number,
        email=user.email,
        is_verified=user.is_verified,
        is_active=user.is_active,
        is_deleted=user.is_deleted,
        total_orders_driven=perf["total_orders_driven"],
        total_revenue_driven=perf["total_revenue_driven"],
        total_commission_earned=perf["total_commission_earned"],
        assigned_coupons=perf["assigned_coupons"],
        created_at=user.created_at,
    )


def _validate_coupon_rules(
    coupon_type: str | None = None,
    discount_type: str | None = None,
    discount_value: float | None = None,
    commission_type: str | None = None,
    commission_value: float | None = None,
    influencer_id: UUID | None = None,
    total_usage_limit: int | None = None,
    per_user_limit: int | None = None,
) -> None:
    if coupon_type is not None and coupon_type not in ("generic", "influencer"):
        raise DiscountServiceError(400, "coupon_type must be 'generic' or 'influencer'.")
    if discount_type is not None and discount_type not in ("percentage", "flat", "bogo"):
        raise DiscountServiceError(400, "discount_type must be 'percentage', 'flat', or 'bogo'.")
    if discount_value is not None and discount_value < 0:
        raise DiscountServiceError(400, "Discount value cannot be negative.")
    if discount_type == "percentage" and discount_value is not None and discount_value > 100.0:
        raise DiscountServiceError(400, "Percentage discount value cannot exceed 100%.")
    if coupon_type == "generic" and influencer_id is not None:
        raise DiscountServiceError(400, "Generic coupons cannot be assigned to an influencer.")
    if coupon_type == "influencer" and influencer_id is None:
        raise DiscountServiceError(400, "Please select a registered influencer for an influencer coupon.")
    if commission_type is not None and commission_type not in ("flat", "percentage"):
        raise DiscountServiceError(400, "commission_type must be 'flat' or 'percentage'.")
    if commission_value is not None and commission_value < 0:
        raise DiscountServiceError(400, "Commission value cannot be negative.")
    if commission_type == "percentage" and commission_value is not None and commission_value > 100.0:
        raise DiscountServiceError(400, "Percentage commission value cannot exceed 100%.")
    if per_user_limit is not None and per_user_limit < 1:
        raise DiscountServiceError(400, "Per-user usage limit must be at least 1.")
    if total_usage_limit is not None:
        if total_usage_limit < 1:
            raise DiscountServiceError(400, "Total usage limit must be at least 1.")
        if per_user_limit is not None and total_usage_limit < per_user_limit:
            raise DiscountServiceError(
                400,
                "Total usage limit must be greater than or equal to the per-user limit.",
            )


def list_ops_coupons(
    db: Session,
    coupon_type: str | None = None,
    is_active: bool | None = None,
    include_deleted: bool = False,
    search: str | None = None,
) -> list[CouponResponse]:
    query = db.query(Coupon)
    if not include_deleted:
        query = query.filter(Coupon.is_deleted == False)
    if coupon_type:
        query = query.filter(Coupon.coupon_type == coupon_type)
    if is_active is not None:
        query = query.filter(Coupon.is_active == is_active)
    if search:
        query = query.filter(Coupon.code.ilike(f"%{search.strip().upper()}%"))

    coupons = query.order_by(Coupon.created_at.desc()).all()

    influencer_ids = {c.influencer_id for c in coupons if c.influencer_id}
    influencers_map: dict[UUID, str] = {}
    if influencer_ids:
        users = db.query(User).filter(User.id.in_(list(influencer_ids))).all()
        influencers_map = {u.id: (u.name or u.phone_number) for u in users}

    return [_serialize_coupon(c, influencers_map.get(c.influencer_id)) for c in coupons]


def create_ops_coupon(db: Session, payload: CouponCreateRequest) -> CouponResponse:
    _validate_coupon_rules(
        coupon_type=payload.coupon_type,
        discount_type=payload.discount_type,
        discount_value=payload.discount_value,
        commission_type=payload.commission_type,
        commission_value=payload.commission_value,
        influencer_id=payload.influencer_id,
        total_usage_limit=payload.total_usage_limit,
        per_user_limit=payload.per_user_limit,
    )

    clean_code = payload.code.strip().upper()
    existing = db.query(Coupon).filter(func.lower(Coupon.code) == clean_code.lower()).first()
    if existing:
        raise DiscountServiceError(400, f"Coupon code '{clean_code}' already exists.")

    inf_name = None
    if payload.influencer_id:
        inf_user = _get_influencer_user(db, payload.influencer_id)
        if not inf_user:
            raise DiscountServiceError(400, "Linked influencer user not found.")
        inf_name = inf_user.name or inf_user.phone_number

    coupon = Coupon(
        code=clean_code,
        description=payload.description,
        coupon_type=payload.coupon_type,
        discount_type=payload.discount_type,
        discount_value=payload.discount_value,
        max_discount_cap=payload.max_discount_cap,
        min_order_value=payload.min_order_value,
        min_quantity=payload.min_quantity,
        bogo_config=payload.bogo_config,
        influencer_id=payload.influencer_id,
        commission_type=payload.commission_type if payload.influencer_id else None,
        commission_value=payload.commission_value if payload.influencer_id else None,
        total_usage_limit=payload.total_usage_limit,
        per_user_limit=payload.per_user_limit,
        start_date=payload.start_date,
        expiry_date=payload.expiry_date,
        is_active=payload.is_active,
        is_deleted=False,
    )
    db.add(coupon)
    db.commit()
    db.refresh(coupon)
    return _serialize_coupon(coupon, inf_name)


def get_ops_coupon(db: Session, coupon_id: UUID) -> CouponResponse:
    coupon = db.query(Coupon).filter(Coupon.id == coupon_id).first()
    if not coupon:
        raise DiscountServiceError(404, "Coupon not found.")
    return _serialize_coupon(coupon, _resolve_influencer_name(db, coupon.influencer_id))


def toggle_ops_coupon(db: Session, coupon_id: UUID) -> CouponResponse:
    coupon = db.query(Coupon).filter(Coupon.id == coupon_id, Coupon.is_deleted == False).first()
    if not coupon:
        raise DiscountServiceError(404, "Coupon not found.")

    coupon.is_active = not coupon.is_active
    db.commit()
    db.refresh(coupon)
    return _serialize_coupon(coupon, _resolve_influencer_name(db, coupon.influencer_id))


def update_ops_coupon(db: Session, coupon_id: UUID, payload: CouponUpdateRequest) -> CouponResponse:
    coupon = db.query(Coupon).filter(Coupon.id == coupon_id, Coupon.is_deleted == False).first()
    if not coupon:
        raise DiscountServiceError(404, "Coupon not found.")

    effective_discount_type = payload.discount_type if payload.discount_type is not None else coupon.discount_type
    effective_discount_value = (
        payload.discount_value if payload.discount_value is not None else float(coupon.discount_value)
    )
    effective_commission_type = (
        payload.commission_type if payload.commission_type is not None else coupon.commission_type
    )
    effective_commission_value = (
        payload.commission_value
        if payload.commission_value is not None
        else (float(coupon.commission_value) if coupon.commission_value is not None else None)
    )
    effective_total_limit = (
        payload.total_usage_limit
        if "total_usage_limit" in payload.model_fields_set
        else coupon.total_usage_limit
    )
    effective_per_user_limit = (
        payload.per_user_limit if payload.per_user_limit is not None else coupon.per_user_limit
    )

    _validate_coupon_rules(
        discount_type=effective_discount_type,
        discount_value=effective_discount_value,
        commission_type=effective_commission_type,
        commission_value=effective_commission_value,
        total_usage_limit=effective_total_limit,
        per_user_limit=effective_per_user_limit,
    )

    if payload.code is not None:
        clean_code = payload.code.strip().upper()
        if clean_code.lower() != coupon.code.lower():
            existing = db.query(Coupon).filter(func.lower(Coupon.code) == clean_code.lower()).first()
            if existing:
                raise DiscountServiceError(400, f"Coupon code '{clean_code}' already exists.")
            coupon.code = clean_code

    if "influencer_id" in payload.model_fields_set:
        if payload.influencer_id is not None:
            if coupon.coupon_type == "generic":
                raise DiscountServiceError(400, "Generic coupons cannot be assigned to an influencer.")
            inf_user = _get_influencer_user(db, payload.influencer_id)
            if not inf_user:
                raise DiscountServiceError(400, "Linked influencer user not found.")
            coupon.influencer_id = payload.influencer_id
        else:
            coupon.influencer_id = None

    nullable_clearable = {"max_discount_cap", "total_usage_limit"}
    for field in (
        "description",
        "discount_type",
        "discount_value",
        "max_discount_cap",
        "min_order_value",
        "min_quantity",
        "bogo_config",
        "commission_type",
        "commission_value",
        "total_usage_limit",
        "per_user_limit",
        "start_date",
        "expiry_date",
        "is_active",
    ):
        val = getattr(payload, field)
        if val is not None or (field in nullable_clearable and field in payload.model_fields_set):
            setattr(coupon, field, val)

    db.commit()
    db.refresh(coupon)
    return _serialize_coupon(coupon, _resolve_influencer_name(db, coupon.influencer_id))


def archive_ops_coupon(db: Session, coupon_id: UUID) -> dict:
    """Soft-deletes a coupon so historical orders/redemptions remain intact and restorable."""
    coupon = db.query(Coupon).filter(Coupon.id == coupon_id).first()
    if not coupon:
        raise DiscountServiceError(404, "Coupon not found.")

    coupon.is_deleted = True
    coupon.is_active = False
    db.commit()
    return {"success": True, "message": f"Coupon '{coupon.code}' has been archived (soft deleted)."}


def restore_ops_coupon(db: Session, coupon_id: UUID) -> CouponResponse:
    """Restores a soft-deleted coupon back to active visibility."""
    coupon = db.query(Coupon).filter(Coupon.id == coupon_id).first()
    if not coupon:
        raise DiscountServiceError(404, "Coupon not found.")

    coupon.is_deleted = False
    coupon.is_active = True
    db.commit()
    db.refresh(coupon)
    return _serialize_coupon(coupon, _resolve_influencer_name(db, coupon.influencer_id))


def list_ops_influencers(db: Session, include_deleted: bool = False) -> list[InfluencerResponse]:
    """Lists all users carrying UserRole.AFFILIATE along with attributed commission performance."""
    query = db.query(User)
    if not include_deleted:
        query = query.filter(User.is_deleted == False)

    users = query.order_by(User.created_at.desc()).all()
    influencers = [u for u in users if u.has_role(UserRole.AFFILIATE)]
    return [_serialize_influencer(db, u) for u in influencers]


def toggle_ops_influencer(db: Session, influencer_id: UUID) -> InfluencerResponse:
    user = _get_influencer_user(db, influencer_id)
    if not user:
        raise DiscountServiceError(404, "Influencer not found.")

    user.is_active = not user.is_active
    db.commit()
    db.refresh(user)
    return _serialize_influencer(db, user)


def update_ops_influencer(db: Session, influencer_id: UUID, payload: InfluencerUpdateRequest) -> InfluencerResponse:
    user = _get_influencer_user(db, influencer_id)
    if not user:
        raise DiscountServiceError(404, "Influencer not found.")

    if payload.name is not None:
        user.name = payload.name
    if payload.phone is not None and payload.phone != user.phone_number:
        existing = db.query(User).filter(User.phone_number == payload.phone, User.id != influencer_id).first()
        if existing:
            raise DiscountServiceError(400, "Another user already has this phone number.")
        user.phone_number = payload.phone
    if payload.email is not None:
        normalized_email = payload.email.strip() or None
        if normalized_email and normalized_email.lower() != (user.email or "").lower():
            existing_email = (
                db.query(User)
                .filter(func.lower(User.email) == normalized_email.lower(), User.id != influencer_id)
                .first()
            )
            if existing_email:
                raise DiscountServiceError(400, "Another user already has this email address.")
        user.email = normalized_email
    if payload.is_active is not None:
        user.is_active = payload.is_active

    db.commit()
    db.refresh(user)
    return _serialize_influencer(db, user)


def delete_ops_influencer(db: Session, influencer_id: UUID) -> dict:
    """Removes UserRole.AFFILIATE from the user and deactivates their linked coupons."""
    user = _get_influencer_user(db, influencer_id, include_deleted=True)
    if not user:
        raise DiscountServiceError(404, "Influencer not found.")

    remove_role(db, user, UserRole.AFFILIATE)
    if not user.roles:
        user.is_deleted = True
        user.is_active = False

    db.query(Coupon).filter(Coupon.influencer_id == influencer_id).update({"is_active": False})
    db.commit()
    return {"success": True, "message": f"Influencer '{user.name or user.phone_number}' has been removed."}


def create_ops_influencer(db: Session, payload: InfluencerCreateRequest) -> InfluencerResponse:
    """
    Registers an affiliate partner in centralized users (is_verified=False until OTP login).
    Coupons are linked afterwards during coupon creation.
    """
    normalized_email = payload.email.strip() if payload.email and payload.email.strip() else None
    user = db.query(User).filter(User.phone_number == payload.phone).first()
    if normalized_email:
        email_owner = db.query(User).filter(func.lower(User.email) == normalized_email.lower()).first()
        if email_owner and (not user or email_owner.id != user.id):
            raise DiscountServiceError(400, "Another user already has this email address.")

    if user:
        if user.has_role(UserRole.AFFILIATE) and not user.is_deleted:
            raise DiscountServiceError(400, "An influencer with this phone number already exists.")
        assign_role(db, user, UserRole.AFFILIATE)
        user.is_deleted = False
        user.is_active = True
        if not user.name:
            user.name = payload.name
        if not user.email and normalized_email:
            user.email = normalized_email
    else:
        user = User(
            phone_number=payload.phone,
            name=payload.name,
            email=normalized_email,
            is_verified=False,
            is_active=True,
        )
        db.add(user)
        db.flush()
        assign_role(db, user, UserRole.AFFILIATE)

    db.commit()
    db.refresh(user)
    return _serialize_influencer(db, user)
