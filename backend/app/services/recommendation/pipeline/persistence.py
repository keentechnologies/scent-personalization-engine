"""Database persistence bridge for the LangGraph Recommendation Engine.

Persists the 5-agent audit trace and recommendations into final_user_recommendation,
then delegates pre_cart_items and default cart initialization to app.services.cart.
"""

from __future__ import annotations

import json
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.recommendation import FinalUserRecommendation
from app.services.cart import initialize_cart_from_recommendations


def persist_recommendation_state(
    db: Session,
    session_id: UUID,
    user_id: UUID,
    state: dict[str, Any],
) -> dict[str, Any]:
    """Saves final recommendations, complete audit trace, and delegates pre-cart setup."""
    final_recs_data = state.get("final_recommendations", {})
    if isinstance(final_recs_data, str):
        final_recs_data = json.loads(final_recs_data)

    recs_list = final_recs_data.get("recommendations", [])

    # 1. Package the complete 5-agent audit trace
    audit_trace = {
        "pipeline_version": "v3_langgraph",
        "target_user_md": state.get("target_user_md", ""),
        "emotional_intent_md": state.get("emotional_intent_md", ""),
        "olfactory_directions_md": state.get("olfactory_directions_md", ""),
        "accord_selection_md": state.get("accord_selection_md", ""),
        "completed_steps": state.get("completed_steps", []),
    }

    # 2. Upsert final_user_recommendation record
    rec_record = (
        db.query(FinalUserRecommendation)
        .filter(FinalUserRecommendation.session_id == session_id)
        .first()
    )

    json_str = json.dumps(final_recs_data, ensure_ascii=False)

    if rec_record:
        rec_record.recommendations = json_str
        rec_record.user_id = user_id
        rec_record.pipeline_version = "v3_langgraph"
        rec_record.audit_trace = audit_trace
    else:
        rec_record = FinalUserRecommendation(
            session_id=session_id,
            user_id=user_id,
            pipeline_version="v3_langgraph",
            recommendations=json_str,
            audit_trace=audit_trace,
        )
        db.add(rec_record)

    db.commit()

    # 3. Delegate pre_cart_items + default Rank 1 cart selection to cart service
    created_pre_items = initialize_cart_from_recommendations(
        db=db,
        session_id=session_id,
        user_id=user_id,
        recommendations=recs_list,
    )

    return {
        "final_user_recommendation_id": str(rec_record.id),
        "session_id": str(session_id),
        "user_id": str(user_id),
        "pre_cart_items_count": len(created_pre_items),
        "recommendations": recs_list,
    }
