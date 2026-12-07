import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.constants.roles import UserRole
from app.core.pricing import get_price_map
from app.models.cart import CartItem, PreCartItem
from app.models.discounts import Coupon, CouponRedemption
from app.models.session import UserSession
from app.models.user import User

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CouponValidationResult:
    valid: bool
    code: str
    reason: str
    message: str
    discount_amount: float = 0.0
    shortfall: float = 0.0
    coupon: Coupon | None = None
    is_subtle_warning: bool = False


def _ensure_utc(dt: datetime) -> datetime:
    """Normalizes naive datetimes (e.g. from SQLite) to UTC-aware for safe comparison."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _is_active_influencer(db: Session, influencer_user_id: UUID | None) -> bool:
    """Returns True only when the linked user exists, is active/non-deleted, and holds AFFILIATE role."""
    if not influencer_user_id:
        return False
    influencer_user = db.query(User).filter(User.id == influencer_user_id).first()
    return bool(
        influencer_user
        and influencer_user.is_active
        and not influencer_user.is_deleted
        and influencer_user.has_role(UserRole.AFFILIATE)
    )


def _calculate_discount_amount(
    coupon: Coupon,
    cart_items: list[dict],
    total_items_price: float,
    total_qty: int,
) -> tuple[bool, str, str, float]:
    """Calculates monetary discount for percentage, flat, and BOGO coupons."""
    dtype = coupon.discount_type.lower()
    dval = float(coupon.discount_value)

    if dtype == "percentage":
        raw_discount = total_items_price * (dval / 100.0)
        discount = min(raw_discount, float(coupon.max_discount_cap)) if coupon.max_discount_cap is not None else raw_discount
    elif dtype == "flat":
        discount = min(dval, total_items_price)
    elif dtype == "bogo":
        bogo = coupon.bogo_config or {}
        buy_qty = max(1, int(bogo.get("buy_qty", 2)))
        free_qty = max(1, int(bogo.get("free_qty", 1)))
        required_qty = buy_qty + free_qty
        if total_qty < required_qty:
            return (
                False,
                "bogo_not_met",
                f"Add at least {required_qty} eligible items in your cart to unlock '{coupon.code}'.",
                0.0,
            )
        item_prices: list[float] = []
        for itm in cart_items:
            price = float(itm.get("price") or itm.get("unit_price") or 0.0)
            qty = max(0, int(itm.get("qty", 1)))
            item_prices.extend([price] * qty)
        item_prices.sort()
        discount = sum(item_prices[:free_qty])
    else:
        return False, "unsupported_discount_type", f"Unsupported discount type '{coupon.discount_type}'.", 0.0

    final_discount = round(max(0.0, min(discount, total_items_price)), 2)
    return True, "ok", f"Coupon '{coupon.code}' applied! You save ₹{final_discount:.0f}.", final_discount


def list_available_generic_coupons(
    db: Session,
    cart_subtotal: float = 0.0,
    total_qty: int = 0,
) -> list[dict]:
    now = datetime.now(timezone.utc)
    coupons = (
        db.query(Coupon)
        .filter(
            Coupon.is_deleted == False,
            Coupon.is_active == True,
            Coupon.coupon_type == "generic",
            Coupon.influencer_id.is_(None),
        )
        .order_by(Coupon.created_at.desc())
        .all()
    )

    available: list[dict] = []
    for c in coupons:
        if c.start_date and now < _ensure_utc(c.start_date):
            continue
        if c.expiry_date and now > _ensure_utc(c.expiry_date):
            continue
        if c.total_usage_limit is not None and (c.usage_count or 0) >= c.total_usage_limit:
            continue

        min_val = float(c.min_order_value or 0.0)
        min_q = int(c.min_quantity or 0)

        is_eligible = True
        shortfall = 0.0
        condition_message: str | None = None

        if cart_subtotal <= 0 or total_qty <= 0:
            is_eligible = False
            shortfall = round(max(0.0, min_val), 2)
            condition_message = (
                f"Min order ₹{min_val:.0f}" if min_val > 0 else "Add fragrances to cart to apply"
            )
        elif cart_subtotal < min_val:
            is_eligible = False
            shortfall = round(min_val - cart_subtotal, 2)
            condition_message = f"Add ₹{shortfall:.0f} more to unlock (min ₹{min_val:.0f})"
        elif min_q > 0 and total_qty < min_q:
            is_eligible = False
            condition_message = f"Requires at least {min_q} item(s) in cart"

        available.append(
            {
                "code": c.code,
                "description": c.description,
                "discount_type": c.discount_type,
                "discount_value": float(c.discount_value),
                "max_discount_cap": float(c.max_discount_cap) if c.max_discount_cap is not None else None,
                "min_order_value": min_val,
                "min_quantity": min_q,
                "is_eligible": is_eligible,
                "shortfall": shortfall,
                "condition_message": condition_message,
                "message": condition_message or c.description or "Eligible for this cart",
            }
        )

    return available


def validate_coupon_application(
    db: Session,
    code: str,
    user_id: UUID | None,
    cart_items: list[dict],
    total_items_price: float,
) -> CouponValidationResult:
    clean_code = (code or "").strip().upper()
    if not clean_code:
        return CouponValidationResult(
            valid=False,
            code="",
            reason="empty_code",
            message="Please enter a coupon code.",
        )

    total_qty = sum(max(0, int(item.get("qty", 0))) for item in (cart_items or []))
    if total_items_price <= 0.0 or total_qty <= 0:
        return CouponValidationResult(
            valid=False,
            code=clean_code,
            reason="empty_cart",
            message="Your cart is empty. Add fragrances before applying a coupon.",
        )

    coupon = (
        db.query(Coupon)
        .filter(func.lower(Coupon.code) == clean_code.lower(), Coupon.is_deleted == False)
        .first()
    )
    if not coupon:
        return CouponValidationResult(
            valid=False,
            code=clean_code,
            reason="not_found",
            message=f"Coupon '{clean_code}' does not exist.",
        )

    if not coupon.is_active:
        return CouponValidationResult(
            valid=False,
            code=coupon.code,
            reason="inactive",
            message=f"Coupon '{coupon.code}' is currently paused.",
        )

    now = datetime.now(timezone.utc)
    if coupon.start_date and now < _ensure_utc(coupon.start_date):
        return CouponValidationResult(
            valid=False,
            code=coupon.code,
            reason="not_started",
            message=f"Coupon '{coupon.code}' promotion has not started yet.",
        )

    if coupon.expiry_date and now > _ensure_utc(coupon.expiry_date):
        return CouponValidationResult(
            valid=False,
            code=coupon.code,
            reason="expired",
            message=f"Coupon '{coupon.code}' has expired.",
        )

    if coupon.total_usage_limit is not None and (coupon.usage_count or 0) >= coupon.total_usage_limit:
        return CouponValidationResult(
            valid=False,
            code=coupon.code,
            reason="global_limit_reached",
            message=f"Coupon '{coupon.code}' has reached its maximum usage limit.",
        )

    if coupon.coupon_type == "influencer" and not _is_active_influencer(db, coupon.influencer_id):
        return CouponValidationResult(
            valid=False,
            code=coupon.code,
            reason="influencer_inactive",
            message=f"Coupon '{coupon.code}' is currently unavailable.",
        )

    if user_id is not None:
        user_usage_count = (
            db.query(CouponRedemption)
            .filter(
                CouponRedemption.coupon_id == coupon.id,
                CouponRedemption.user_id == user_id,
            )
            .count()
        )
        if user_usage_count >= (coupon.per_user_limit or 1):
            return CouponValidationResult(
                valid=False,
                code=coupon.code,
                reason="already_used",
                message="You have already used this coupon.",
            )

    min_spend = float(coupon.min_order_value or 0.0)
    if total_items_price < min_spend:
        diff = round(min_spend - total_items_price, 2)
        return CouponValidationResult(
            valid=False,
            code=coupon.code,
            reason="min_order_not_met",
            shortfall=diff,
            is_subtle_warning=True,
            message=f"Your order value doesn't qualify for '{coupon.code}' yet — add ₹{diff:.0f} more (min ₹{min_spend:.0f}).",
        )

    min_qty = int(coupon.min_quantity or 0)
    if min_qty > 0 and total_qty < min_qty:
        return CouponValidationResult(
            valid=False,
            code=coupon.code,
            reason="min_quantity_not_met",
            is_subtle_warning=True,
            message=f"Your cart needs at least {min_qty} item(s) to qualify for '{coupon.code}'.",
        )

    ok, reason, msg, final_discount = _calculate_discount_amount(
        coupon=coupon,
        cart_items=cart_items,
        total_items_price=total_items_price,
        total_qty=total_qty,
    )
    if not ok:
        return CouponValidationResult(
            valid=False,
            code=coupon.code,
            reason=reason,
            is_subtle_warning=(reason == "bogo_not_met"),
            message=msg,
        )

    return CouponValidationResult(
        valid=True,
        code=coupon.code,
        reason="ok",
        message=msg,
        discount_amount=final_discount,
        coupon=coupon,
    )


def apply_coupon_for_cart(
    db: Session,
    code: str,
    current_user_id: UUID | None = None,
    session_id: UUID | None = None,
    items: list | None = None,
) -> dict:
    """
    Resolves user identity and authoritative cart item pricing (from PriceConfig or DB CartItem),
    validates coupon eligibility, and returns a response-ready dict for the storefront Cart UI.
    Only resolves DB cart items or per-user redemption checks for an authenticated user.
    """
    resolved_user_id = current_user_id

    price_map = get_price_map(db)
    cart_items: list[dict] = []
    subtotal = 0.0

    if items:
        for item in items:
            size = getattr(item, "size", None) if not isinstance(item, dict) else item.get("size")
            raw_price = getattr(item, "price", 0.0) if not isinstance(item, dict) else item.get("price", 0.0)
            qty = int(getattr(item, "qty", 1) if not isinstance(item, dict) else item.get("qty", 1))
            unit_price = float(price_map.get(size, raw_price)) if size else float(raw_price)
            subtotal += unit_price * qty
            cart_items.append({"size": size, "price": unit_price, "qty": qty})
    elif session_id is not None and resolved_user_id is not None:
        db_items = (
            db.query(CartItem)
            .join(PreCartItem, CartItem.pre_cart_item_id == PreCartItem.id)
            .filter(
                PreCartItem.session_id == session_id,
                PreCartItem.user_id == resolved_user_id,
            )
            .all()
        )
        for c_item in db_items:
            unit_price = float(price_map.get(c_item.size, price_map.get("100ml", 1200.0)))
            subtotal += unit_price * c_item.qty
            cart_items.append({"size": c_item.size, "price": unit_price, "qty": c_item.qty})

    result = validate_coupon_application(
        db=db,
        code=code,
        user_id=resolved_user_id,
        cart_items=cart_items,
        total_items_price=round(subtotal, 2),
    )

    coupon_obj = result.coupon
    rounded_subtotal = round(subtotal, 2)
    return {
        "valid": result.valid,
        "code": result.code,
        "reason": result.reason,
        "is_subtle_warning": result.is_subtle_warning,
        "shortfall": result.shortfall,
        "description": coupon_obj.description if coupon_obj else None,
        "discount_type": coupon_obj.discount_type if coupon_obj else None,
        "discount_value": float(coupon_obj.discount_value) if coupon_obj else None,
        "max_discount_cap": (
            float(coupon_obj.max_discount_cap)
            if coupon_obj and coupon_obj.max_discount_cap is not None
            else None
        ),
        "discount_amount": result.discount_amount,
        "subtotal": rounded_subtotal,
        "new_subtotal": round(max(0.0, rounded_subtotal - result.discount_amount), 2),
        "message": result.message,
    }


def record_coupon_redemption(
    db: Session,
    coupon_id: UUID,
    order_id: UUID,
    user_id: UUID,
    order_subtotal: float,
    discount_amount: float,
) -> CouponRedemption:
    """
    Called upon successful payment verification (idempotent per order_id).
    Records the coupon usage, increments usage_count, and snapshots earned influencer commission.
    """
    existing = db.query(CouponRedemption).filter(CouponRedemption.order_id == order_id).first()
    if existing:
        return existing

    coupon = db.query(Coupon).filter(Coupon.id == coupon_id).first()
    if not coupon:
        raise ValueError(f"Coupon ID {coupon_id} not found.")

    coupon.usage_count = (coupon.usage_count or 0) + 1

    influencer_id = coupon.influencer_id
    commission_amount = 0.0
    if (
        influencer_id
        and coupon.commission_type
        and coupon.commission_value is not None
        and _is_active_influencer(db, influencer_id)
    ):
        comm_type = coupon.commission_type.lower()
        comm_val = float(coupon.commission_value)
        if comm_type == "percentage":
            commission_amount = round(order_subtotal * (comm_val / 100.0), 2)
        else:
            commission_amount = round(comm_val, 2)

    redemption = CouponRedemption(
        coupon_id=coupon.id,
        order_id=order_id,
        user_id=user_id,
        order_subtotal=order_subtotal,
        discount_amount=discount_amount,
        influencer_id=influencer_id,
        commission_amount=commission_amount,
    )
    db.add(redemption)
    db.commit()
    db.refresh(redemption)
    return redemption


def get_influencer_performance(db: Session, influencer_user_id: UUID) -> dict:
    """Aggregates orders driven, revenue, and total commission owed for an influencer user."""
    redemptions = (
        db.query(CouponRedemption)
        .filter(CouponRedemption.influencer_id == influencer_user_id)
        .all()
    )

    total_orders = len(redemptions)
    total_revenue = sum(float(r.order_subtotal) for r in redemptions)
    total_commission_earned = sum(float(r.commission_amount) for r in redemptions)

    coupons = (
        db.query(Coupon)
        .filter(Coupon.influencer_id == influencer_user_id, Coupon.is_deleted == False)
        .all()
    )
    coupon_codes = [c.code for c in coupons]

    return {
        "total_orders_driven": total_orders,
        "total_revenue_driven": round(total_revenue, 2),
        "total_commission_earned": round(total_commission_earned, 2),
        "assigned_coupons": coupon_codes,
    }
