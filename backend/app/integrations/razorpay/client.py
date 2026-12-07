import logging
import razorpay
from uuid6 import uuid7

from app.core.config import settings

logger = logging.getLogger(__name__)


class RazorpayError(Exception):
    pass


def _get_client() -> razorpay.Client | None:
    key_id = (settings.RAZORPAY_KEY_ID or "").strip()
    key_secret = (settings.RAZORPAY_KEY_SECRET or "").strip()
    if key_id and key_secret:
        return razorpay.Client(auth=(key_id, key_secret))

    is_deployed = (settings.ENVIRONMENT or "development").strip().lower() in ("staging", "production")
    if is_deployed:
        raise RazorpayError("Payment gateway credentials are not configured.")

    return None


def create_razorpay_order(amount_paise: int, receipt: str) -> str:
    if amount_paise < 100:
        raise RazorpayError("Payable amount must be at least ₹1 to process online payment.")

    client = _get_client()
    if client is None:
        logger.warning("Razorpay keys missing in non-production; returning mock order ID.")
        return f"order_{uuid7().hex[:14]}"

    try:
        razorpay_order = client.order.create(
            {
                "amount": amount_paise,
                "currency": "INR",
                "receipt": receipt,
                "payment_capture": 1,
            }
        )
        return razorpay_order["id"]
    except Exception as exc:
        logger.exception("Razorpay order creation failed: %s", exc)
        raise RazorpayError("Unable to initialize payment gateway. Please try again.") from exc


def verify_razorpay_signature(
    razorpay_order_id: str | None,
    razorpay_payment_id: str | None,
    razorpay_signature: str | None,
) -> None:
    client = _get_client()
    if client is None:
        logger.warning("Razorpay keys missing in non-production; skipping signature check.")
        return

    if not razorpay_order_id or not razorpay_payment_id or not razorpay_signature:
        raise RazorpayError("Missing Razorpay payment verification details.")

    try:
        client.utility.verify_payment_signature(
            {
                "razorpay_order_id": razorpay_order_id,
                "razorpay_payment_id": razorpay_payment_id,
                "razorpay_signature": razorpay_signature,
            }
        )
    except Exception as exc:
        logger.warning("Razorpay signature verification failed for order %s: %s", razorpay_order_id, exc)
        raise RazorpayError("Payment signature verification failed.") from exc
