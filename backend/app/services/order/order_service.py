import logging
from datetime import datetime, timezone
from uuid import UUID
from uuid6 import uuid7
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.pricing import get_price_map
from app.integrations.razorpay import (
    RazorpayError,
    create_razorpay_order,
    verify_razorpay_signature,
)
from app.models.address import Address
from app.models.cart import CartItem, PreCartItem
from app.models.order import Order, OrderItem
from app.services.address import get_user_address
from app.services.discounts import record_coupon_redemption, validate_coupon_application
from app.services.pincode import check_pincode_delivery
from app.services.session import mark_session_completed

logger = logging.getLogger(__name__)


async def _calculate_order_costs(
    db: Session,
    session_id: UUID,
    user_id: UUID,
    pincode: str,
) -> tuple[float, float, float, list]:
    cart_items = (
        db.query(CartItem)
        .join(PreCartItem, CartItem.pre_cart_item_id == PreCartItem.id)
        .filter(PreCartItem.session_id == session_id, PreCartItem.user_id == user_id)
        .all()
    )

    if not cart_items:
        raise ValueError("Cart is empty.")

    price_map = get_price_map(db)

    total_items_price = 0.0
    item_details = []

    for c_item in cart_items:
        pre_item = db.query(PreCartItem).filter(PreCartItem.id == c_item.pre_cart_item_id).first()
        if not pre_item:
            continue

        unit_price = price_map.get(c_item.size, price_map.get("100ml", 1200.0))
        item_total = unit_price * c_item.qty
        total_items_price += item_total

        item_details.append(
            {
                "cart_item": c_item,
                "pre_cart_item": pre_item,
                "unit_price": unit_price,
                "item_total": item_total,
            }
        )

    delivery_charge = 100.0
    delivery_discount = 100.0
    try:
        delivery_check = await check_pincode_delivery(pincode)
        if delivery_check.get("success"):
            delivery_charge = round(float(delivery_check.get("delivery_charge", 100.0)), 2)
            delivery_discount = round(float(delivery_check.get("delivery_discount", 100.0)), 2)
    except Exception as exc:
        logger.warning("NimbusPost delivery check failed for pincode %s: %s", pincode, exc)
        delivery_charge = 100.0
        delivery_discount = 100.0

    return total_items_price, delivery_charge, delivery_discount, item_details


def _evaluate_discount_and_payable(
    db: Session,
    user_id: UUID,
    item_details: list,
    total_items_price: float,
    delivery_charge: float,
    coupon_code: str | None,
    delivery_discount: float = 0.0,
) -> dict:
    """Evaluates an optional coupon code and returns discount/payable amounts."""
    discount_amount = 0.0
    applied_coupon_id = None
    applied_coupon_code = None
    coupon_message = None
    is_coupon_valid = True

    if coupon_code and coupon_code.strip():
        cart_items_for_discount = [
            {"price": d["unit_price"], "qty": d["cart_item"].qty, "size": d["cart_item"].size}
            for d in item_details
        ]
        validation = validate_coupon_application(
            db=db,
            code=coupon_code,
            user_id=user_id,
            cart_items=cart_items_for_discount,
            total_items_price=total_items_price,
        )
        coupon_message = validation.message
        is_coupon_valid = bool(validation.valid and validation.coupon)
        if is_coupon_valid and validation.coupon:
            discount_amount = validation.discount_amount
            applied_coupon_id = validation.coupon.id
            applied_coupon_code = validation.coupon.code

    net_delivery = max(0.0, delivery_charge - delivery_discount)
    payable_amount = round(max(0.0, total_items_price + net_delivery - discount_amount), 2)
    return {
        "discount_amount": discount_amount,
        "applied_coupon_id": applied_coupon_id,
        "applied_coupon_code": applied_coupon_code,
        "coupon_message": coupon_message,
        "is_coupon_valid": is_coupon_valid,
        "payable_amount": payable_amount,
    }


def _current_indian_fy_code() -> str:
    """Returns 4-digit Indian Financial Year code, e.g. '2627' for Apr 2026 - Mar 2027."""
    now = datetime.now(timezone.utc)
    start_year = now.year if now.month >= 4 else now.year - 1
    return f"{start_year % 100:02d}{(start_year + 1) % 100:02d}"


def _generate_order_number(db: Session) -> str:
    """
    Generates a unique, GST Rule 46 compliant order/invoice number (max 16 chars),
    e.g. 'CS-2627-000001', using Postgres sequence in production and uuid fallback on SQLite.
    """
    fy_code = _current_indian_fy_code()
    dialect_name = db.bind.dialect.name if db.bind is not None else ""
    if dialect_name == "postgresql":
        seq_val = db.execute(text("SELECT nextval('order_number_seq')")).scalar_one()
        return f"CS-{fy_code}-{seq_val:06d}"
    return f"CS-{fy_code}-{uuid7().hex[:6].upper()}"


def _format_address_details(address: Address) -> dict:
    return {
        "consignee_name": address.consignee_name,
        "phone_number": address.phone_number,
        "secondary_phone_number": address.secondary_phone_number,
        "address_type": address.address_type,
        "address_line_1": address.address_line_1,
        "address_line_2": address.address_line_2,
        "city": address.city,
        "state": address.state,
        "pincode": address.pincode,
    }


async def get_checkout_summary(
    db: Session,
    session_id: UUID,
    user_id: UUID,
    address_id: UUID,
    coupon_code: str | None = None,
) -> dict:
    address = get_user_address(db, user_id, address_id)
    if not address:
        return {"success": False, "message": "Shipping address not found."}

    try:
        total_items_price, delivery_charge, delivery_discount, item_details = await _calculate_order_costs(
            db, session_id, user_id, address.pincode
        )
    except ValueError as exc:
        return {"success": False, "message": str(exc)}

    formatted_items = []
    for detail in item_details:
        c_item = detail["cart_item"]
        pre_item = detail["pre_cart_item"]
        formatted_items.append(
            {
                "pre_cart_item_id": str(pre_item.id),
                "combo_name": pre_item.combo_name,
                "size": c_item.size,
                "qty": c_item.qty,
                "price": detail["unit_price"],
                "total_price": detail["item_total"],
                "image_url": pre_item.image_url,
                "visual_family_id": pre_item.visual_family_id,
            }
        )

    pricing = _evaluate_discount_and_payable(
        db=db,
        user_id=user_id,
        item_details=item_details,
        total_items_price=total_items_price,
        delivery_charge=delivery_charge,
        coupon_code=coupon_code,
        delivery_discount=delivery_discount,
    )

    return {
        "success": True,
        "items": formatted_items,
        "total_items_price": total_items_price,
        "delivery_charge": delivery_charge,
        "delivery_discount": delivery_discount,
        "discount_amount": pricing["discount_amount"],
        "coupon_code": pricing["applied_coupon_code"],
        "coupon_message": pricing["coupon_message"],
        "payable_amount": pricing["payable_amount"],
        "address": _format_address_details(address),
    }


async def create_order(
    db: Session,
    session_id: UUID,
    user_id: UUID,
    address_id: UUID,
    coupon_code: str | None = None,
) -> dict:
    address = get_user_address(db, user_id, address_id)
    if not address:
        return {"success": False, "message": "Shipping address not found."}

    try:
        total_items_price, delivery_charge, delivery_discount, item_details = await _calculate_order_costs(
            db, session_id, user_id, address.pincode
        )
    except ValueError as exc:
        return {"success": False, "message": str(exc)}

    pricing = _evaluate_discount_and_payable(
        db=db,
        user_id=user_id,
        item_details=item_details,
        total_items_price=total_items_price,
        delivery_charge=delivery_charge,
        coupon_code=coupon_code,
        delivery_discount=delivery_discount,
    )

    if coupon_code and coupon_code.strip() and not pricing["is_coupon_valid"]:
        return {"success": False, "message": f"Coupon validation failed: {pricing['coupon_message']}"}

    payable_amount = pricing["payable_amount"]
    amount_paise = int(round(payable_amount * 100))

    order = Order(
        user_id=user_id,
        session_id=session_id,
        address_id=address_id,
        total_amount=total_items_price,
        delivery_charge=delivery_charge,
        delivery_discount=delivery_discount,
        discount_amount=pricing["discount_amount"],
        coupon_id=pricing["applied_coupon_id"],
        coupon_code=pricing["applied_coupon_code"],
        payable_amount=payable_amount,
        status="pending_payment",
    )
    db.add(order)
    db.flush()  # Populates auto-generated order.id so Razorpay receipt stays 1-to-1 with orders.id

    try:
        razorpay_order_id = create_razorpay_order(
            amount_paise=amount_paise,
            receipt=f"rec_{order.id.hex}",
        )
    except RazorpayError as exc:
        db.rollback()
        return {"success": False, "message": str(exc)}

    order.razorpay_order_id = razorpay_order_id
    db.commit()
    db.refresh(order)

    return {
        "success": True,
        "order_id": str(order.id),
        "payable_amount": float(order.payable_amount),
        "delivery_discount": float(order.delivery_discount or 0.0),
        "discount_amount": float(order.discount_amount),
        "coupon_code": order.coupon_code,
        "razorpay_order_id": order.razorpay_order_id,
        "razorpay_key_id": settings.RAZORPAY_KEY_ID,
    }


def verify_payment(
    db: Session,
    order_id: UUID,
    user_id: UUID,
    razorpay_payment_id: str | None,
    razorpay_signature: str | None,
) -> dict:
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == user_id).first()
    if not order:
        return {"success": False, "message": "Order not found."}

    if order.status != "pending_payment":
        return {"success": False, "message": f"Order already processed. Current status: {order.status}"}

    try:
        verify_razorpay_signature(
            razorpay_order_id=order.razorpay_order_id,
            razorpay_payment_id=razorpay_payment_id,
            razorpay_signature=razorpay_signature,
        )
    except RazorpayError as exc:
        return {"success": False, "message": str(exc)}

    try:
        cart_items = (
            db.query(CartItem)
            .join(PreCartItem, CartItem.pre_cart_item_id == PreCartItem.id)
            .filter(PreCartItem.session_id == order.session_id, PreCartItem.user_id == user_id)
            .all()
        )

        if not cart_items:
            return {"success": False, "message": "No active cart items found to place this order."}

        price_map = get_price_map(db)

        for c_item in cart_items:
            pre_item = db.query(PreCartItem).filter(PreCartItem.id == c_item.pre_cart_item_id).first()
            if not pre_item:
                continue

            unit_price = price_map.get(c_item.size, price_map.get("100ml", 1200.0))

            db.add(
                OrderItem(
                    order_id=order.id,
                    size=c_item.size,
                    qty=c_item.qty,
                    price=unit_price,
                    combo_name=pre_item.combo_name,
                    description=pre_item.description,
                    accord_1_id=pre_item.accord_1_id,
                    accord_1_volume_ml=pre_item.accord_1_volume_ml,
                    accord_2_id=pre_item.accord_2_id,
                    accord_2_volume_ml=pre_item.accord_2_volume_ml,
                    accord_3_id=pre_item.accord_3_id,
                    accord_3_volume_ml=pre_item.accord_3_volume_ml,
                )
            )

        cart_item_ids = [c.id for c in cart_items]
        db.query(CartItem).filter(CartItem.id.in_(cart_item_ids)).delete(synchronize_session=False)

        order.status = "payment_completed"
        order.razorpay_payment_id = razorpay_payment_id or f"pay_{str(uuid7()).replace('-', '')[:14]}"
        order.razorpay_signature = razorpay_signature or f"sig_{str(uuid7()).replace('-', '')[:14]}"
        if not order.order_number:
            order.order_number = _generate_order_number(db)

        from app.services.ops_production_service import create_ops_work_order_for_order
        create_ops_work_order_for_order(db=db, order=order)

        if order.coupon_id:
            try:
                record_coupon_redemption(
                    db=db,
                    coupon_id=order.coupon_id,
                    order_id=order.id,
                    user_id=order.user_id,
                    order_subtotal=float(order.total_amount),
                    discount_amount=float(order.discount_amount),
                )
            except Exception as cr_err:
                logger.warning("Failed to record coupon redemption for order %s: %s", order.id, cr_err)

        mark_session_completed(db=db, session_id=order.session_id, commit=False)

        db.commit()
        return {
            "success": True,
            "message": "Payment verified successfully. Order transferred to production.",
            "order_number": order.order_number,
        }
    except Exception as exc:
        db.rollback()
        logger.exception("Failed to complete order verification for order %s: %s", order_id, exc)
        return {"success": False, "message": f"Failed to complete order verification: {str(exc)}"}


def get_order_history(db: Session, user_id: UUID) -> list:
    orders = (
        db.query(Order)
        .filter(Order.user_id == user_id)
        .order_by(Order.created_at.desc())
        .all()
    )

    history_list = []
    for order in orders:
        if order.status in ["pending_payment", "payment_failed"]:
            continue

        address = db.query(Address).filter(Address.id == order.address_id).first()
        if not address:
            continue

        items = db.query(OrderItem).filter(OrderItem.order_id == order.id).all()

        formatted_items = [
            {
                "id": it.id,
                "size": it.size,
                "qty": it.qty,
                "price": float(it.price),
                "combo_name": it.combo_name,
                "description": it.description,
                "accord_1_id": it.accord_1_id,
                "accord_1_volume_ml": float(it.accord_1_volume_ml),
                "accord_2_id": it.accord_2_id,
                "accord_2_volume_ml": float(it.accord_2_volume_ml) if it.accord_2_volume_ml else None,
                "accord_3_id": it.accord_3_id,
                "accord_3_volume_ml": float(it.accord_3_volume_ml) if it.accord_3_volume_ml else None,
            }
            for it in items
        ]

        history_list.append(
            {
                "id": order.id,
                "order_number": order.order_number,
                "created_at": order.created_at,
                "status": order.status,
                "total_amount": float(order.total_amount),
                "delivery_charge": float(order.delivery_charge),
                "delivery_discount": float(order.delivery_discount or 0.0),
                "discount_amount": float(order.discount_amount or 0.0),
                "coupon_code": order.coupon_code,
                "payable_amount": float(order.payable_amount),
                "address": _format_address_details(address),
                "items": formatted_items,
            }
        )

    return history_list
