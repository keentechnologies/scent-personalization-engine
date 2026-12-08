from uuid import UUID
from sqlalchemy.orm import Session

from app.integrations.nimbus_post.client import NimbusPostClient
from app.models.pincode_reference_data import (
    PincodeCityStateMappingTable,
)
from app.services.quiz.climate_service import ClimateScoreService
from app.services.session import get_owned_session

FREE_DELIVERY_THRESHOLD_INR = 100


def _validate_pincode(pincode: str) -> None:
    """Validate that pincode is a 6-digit numeric string."""
    if not pincode.isdigit():
        raise ValueError("Pincode must contain only digits")

    if len(pincode) != 6:
        raise ValueError("Pincode must be exactly 6 digits")


def _extract_courier_options(response: dict) -> list[dict]:
    """Safely extract courier options from NimbusPost serviceability response."""
    raw_data = response.get("data")
    if isinstance(raw_data, dict):
        return raw_data.get("couriers") or []
    if isinstance(raw_data, list):
        return raw_data
    return []


async def check_pincode_delivery(
    pincode: str,
    db: Session | None = None,
    session_id: UUID | None = None,
    user_id: UUID | None = None,
) -> dict:
    """Check pincode serviceability, save pincode to session, and compute climate score."""
    _validate_pincode(pincode)

    client = NimbusPostClient()
    response = await client.check_serviceability(pincode=pincode)

    status = response.get("status")
    courier_options = _extract_courier_options(response)

    if not status or not courier_options:
        return {
            "success": False,
            "valid_pincode": False,
            "free_delivery": False,
            "delivery_charge": 0.0,
            "delivery_discount": 0.0,
            "message": "Your entered pincode is not valid. Please enter a correct pincode.",
        }

    # Save pincode to session and calculate climate score when session context is provided
    if db is not None and session_id is not None and user_id is not None:
        session = get_owned_session(db=db, session_id=session_id, user_id=user_id)
        if session:
            session.pincode = pincode
            db.commit()
            ClimateScoreService(db=db).generate_climate_profile(
                session_id=session_id,
                pincode=pincode,
            )

    cheapest_option = min(
        courier_options,
        key=lambda option: option.get("total_charges", float("inf")),
    )
    cheapest_charge = round(float(cheapest_option.get("total_charges", 0)), 2)
    is_free_delivery = cheapest_charge < FREE_DELIVERY_THRESHOLD_INR
    delivery_discount = (
        cheapest_charge if is_free_delivery else float(FREE_DELIVERY_THRESHOLD_INR)
    )

    return {
        "success": True,
        "valid_pincode": True,
        "free_delivery": is_free_delivery,
        "delivery_charge": cheapest_charge,
        "delivery_discount": delivery_discount,
        "message": None,
    }


def lookup_pincode_city_state(
    db: Session,
    pincode: str,
):
    """Look up city and state for a pincode from the local mapping table."""
    return (
        db.query(PincodeCityStateMappingTable)
        .filter(PincodeCityStateMappingTable.pincode == pincode)
        .first()
    )
