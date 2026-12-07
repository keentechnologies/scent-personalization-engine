import re
from pathlib import Path
from typing import Any
from uuid import UUID
from sqlalchemy.orm import Session
from app.core.pricing import get_price_map
from app.models.cart import CartActivityTrace, CartItem, PreCartItem
from app.models.accord_scoring import MasterAccordTable

STATIC_PERFUMES_DIR = Path(__file__).resolve().parents[2] / "static" / "perfumes"


def resolve_perfume_image_url(visual_family_id: str | None) -> str:
    """Resolves the static image URL for a visual family ID with fallback."""
    if not visual_family_id:
        return "/static/perfumes/default_perfume.png"

    png_path = STATIC_PERFUMES_DIR / f"{visual_family_id}.png"
    webp_path = STATIC_PERFUMES_DIR / f"{visual_family_id}.webp"

    if png_path.exists():
        return f"/static/perfumes/{visual_family_id}.png"
    if webp_path.exists():
        return f"/static/perfumes/{visual_family_id}.webp"

    return "/static/perfumes/default_perfume.png"


def initialize_cart_from_recommendations(
    db: Session,
    session_id: UUID,
    user_id: UUID,
    recommendations: list[dict[str, Any]],
) -> list[PreCartItem]:
    """Populates pre_cart_items from recommendations and auto-selects Rank 1 in cart_items."""
    db.query(PreCartItem).filter(PreCartItem.session_id == session_id).delete()

    created_pre_items: list[PreCartItem] = []
    for rank, rec in enumerate(recommendations, start=1):
        v_fam = rec.get("visual_family_id")
        pre_item = PreCartItem(
            user_id=user_id,
            session_id=session_id,
            recommendation_rank=rank,
            is_default_selected=(rank == 1),
            combo_name=rec.get("name", f"Option {rank}"),
            description=rec.get("short_description", ""),
            justification=rec.get("short_description", ""),
            visual_family_id=v_fam,
            image_url=resolve_perfume_image_url(v_fam),
            match_score=rec.get("match_score"),
            fragrance_family=rec.get("fragrance_family"),
            personality_tags=rec.get("personality_tags"),
            accord_1_id=rec.get("accord_1_nm", ""),
            accord_1_role=rec.get("accord_1_role"),
            accord_1_volume_ml=float(rec.get("accord_1_ml", 0)),
            accord_2_id=rec.get("accord_2_nm"),
            accord_2_role=rec.get("accord_2_role"),
            accord_2_volume_ml=float(rec.get("accord_2_ml", 0)) if rec.get("accord_2_ml") else None,
            accord_3_id=rec.get("accord_3_nm"),
            accord_3_role=rec.get("accord_3_role"),
            accord_3_volume_ml=float(rec.get("accord_3_ml", 0)) if rec.get("accord_3_ml") else None,
            quantity=1,
        )
        db.add(pre_item)
        created_pre_items.append(pre_item)

    db.commit()

    rank_1_item = next((item for item in created_pre_items if item.recommendation_rank == 1), None)
    if rank_1_item:
        db.add(
            CartItem(
                pre_cart_item_id=rank_1_item.id,
                qty=1,
                size="100ml",
            )
        )
        db.add(
            CartActivityTrace(
                user_id=user_id,
                session_id=session_id,
                pre_cart_item_id=rank_1_item.id,
                combo_name=rank_1_item.combo_name,
                action_type="add_card",
                size="100ml",
                old_qty=0,
                new_qty=1,
            )
        )
        db.commit()

    return created_pre_items

def _get_accord_name_map(db: Session) -> dict:
    """Returns a dict mapping accord keys and variants to canonical display names."""
    master_accords = db.query(MasterAccordTable).all()
    mapping = {}
    for acc in master_accords:
        mapping[acc.key] = acc.name
        mapping[acc.name] = acc.name
        norm = re.sub(r"[^a-zA-Z0-9]", "", acc.name).lower()
        mapping[norm] = acc.name
    return mapping


def _resolve_accord_name(aid: str | None, name_map: dict) -> str:
    if not aid:
        return ""
    if aid in name_map:
        return name_map[aid]
    norm = re.sub(r"[^a-zA-Z0-9]", "", aid).lower()
    return name_map.get(norm, aid)


def get_cart_data(db: Session, session_id: UUID, user_id: UUID) -> dict:
    """
    Fetches the 3 recommendation combinations (pre_cart_items) generated for the session,
    along with any active cart selections (sizes & quantities) from cart_items.
    """
    # 1. Fetch pre_cart_items
    pre_items = (
        db.query(PreCartItem)
        .filter(
            PreCartItem.session_id == session_id,
            PreCartItem.user_id == user_id
        )
        .order_by(PreCartItem.recommendation_rank)
        .all()
    )

    if not pre_items:
        return {"success": False, "message": "No recommendations found for this session."}

    accord_name_map = _get_accord_name_map(db)

    # 2. Fetch cart_items linked to these pre_cart_items
    pre_item_ids = [item.id for item in pre_items]
    cart_items = (
        db.query(CartItem)
        .filter(CartItem.pre_cart_item_id.in_(pre_item_ids))
        .all()
    )

    # Group cart selections by pre_cart_item_id
    cart_items_map = {}
    for c_item in cart_items:
        cart_items_map.setdefault(c_item.pre_cart_item_id, []).append({
            "cart_item_id": str(c_item.id),
            "qty": c_item.qty,
            "size": c_item.size
        })

    formatted_combinations = []
    for item in pre_items:
        formula = []
        if item.accord_1_id:
            formula.append({
                "accord_id": item.accord_1_id,
                "accord_name": _resolve_accord_name(item.accord_1_id, accord_name_map),
                "volume_ml": float(item.accord_1_volume_ml)
            })
        if item.accord_2_id:
            formula.append({
                "accord_id": item.accord_2_id,
                "accord_name": _resolve_accord_name(item.accord_2_id, accord_name_map),
                "volume_ml": float(item.accord_2_volume_ml)
            })
        if item.accord_3_id:
            formula.append({
                "accord_id": item.accord_3_id,
                "accord_name": _resolve_accord_name(item.accord_3_id, accord_name_map),
                "volume_ml": float(item.accord_3_volume_ml)
            })

        formatted_combinations.append({
            "pre_cart_item_id": str(item.id),
            "recommendation_rank": item.recommendation_rank,
            "is_default_selected": item.is_default_selected,
            "combo_name": item.combo_name,
            "description": item.description,
            "justification": item.justification or "",
            "formula": formula,
            "selections": cart_items_map.get(item.id, []),
            "visual_family_id": item.visual_family_id,
            "image_url": item.image_url,
            "match_score": item.match_score,
            "fragrance_family": item.fragrance_family,
            "personality_tags": item.personality_tags or [],
        })

    return {
        "success": True,
        "session_id": str(session_id),
        "combinations": formatted_combinations,
        "prices": get_price_map(db),
    }


def save_cart_selection(
    db: Session,
    session_id: UUID,
    user_id: UUID,
    payload_items: list
) -> dict:
    """
    Bulk saves/replaces the selections for this user session in the cart_items table.
    Expects payload_items format:
    [
        {
            "pre_cart_item_id": "uuid-string",
            "selections": [{"size": "50ml", "qty": 1}, ...]
        }
    ]
    """
    try:
        # Fetch pre_cart_items for validation
        pre_items = (
            db.query(PreCartItem)
            .filter(
                PreCartItem.session_id == session_id,
                PreCartItem.user_id == user_id
            )
            .all()
        )
        pre_item_ids = {item.id for item in pre_items}

        # Validate pre_cart_item_ids
        for item in payload_items:
            p_id = UUID(item["pre_cart_item_id"])
            if p_id not in pre_item_ids:
                return {"success": False, "message": f"Invalid pre_cart_item_id: {p_id}"}

        # Remove existing cart_items for these pre_cart_items
        db.query(CartItem).filter(CartItem.pre_cart_item_id.in_(list(pre_item_ids))).delete(
            synchronize_session=False
        )

        # Create new cart_items
        for item in payload_items:
            p_id = UUID(item["pre_cart_item_id"])
            selections = item.get("selections", [])
            for sel in selections:
                size = sel.get("size")
                qty = sel.get("qty", 1)
                if qty > 0:
                    cart_item = CartItem(
                        pre_cart_item_id=p_id,
                        size=size,
                        qty=qty
                    )
                    db.add(cart_item)

        db.commit()
        return {"success": True, "message": "Cart selections saved successfully."}
    except Exception as e:
        db.rollback()
        return {"success": False, "message": f"Failed to save cart: {str(e)}"}


def log_cart_activity_trace(
    db: Session,
    session_id: UUID,
    user_id: UUID,
    pre_cart_item_id: UUID | None,
    combo_name: str | None,
    action_type: str,
    size: str | None,
    old_qty: int | None,
    new_qty: int | None
) -> dict:
    """Logs a single user action to cart_activity_traces in real-time."""
    try:
        trace = CartActivityTrace(
            user_id=user_id,
            session_id=session_id,
            pre_cart_item_id=pre_cart_item_id,
            combo_name=combo_name,
            action_type=action_type,
            size=size,
            old_qty=old_qty,
            new_qty=new_qty
        )
        db.add(trace)
        db.commit()
        return {"success": True, "message": "Activity trace logged."}
    except Exception as e:
        db.rollback()
        return {"success": False, "message": f"Failed to log activity trace: {str(e)}"}
