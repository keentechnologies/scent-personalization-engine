from sqlalchemy.orm import Session

from app.models.session import UserSession
from app.services.accord_scoring import compute_and_store_all_accord_scores
from app.services.recommendation.pipeline.orchestrator import execute_recommendation_pipeline


def generate_recommendation(
    db: Session,
    current_user,
    payload,
):
    session = (
        db.query(UserSession)
        .filter(UserSession.id == payload.session_id)
        .first()
    )

    if not session:
        return {
            "success": False,
            "message": "Quiz session not found.",
        }

    if session.user_id != current_user.id:
        return {
            "success": False,
            "message": "Unauthorized session access.",
        }

    # STEP 1 -> Final accord table generation
    try:
        accord_scores = compute_and_store_all_accord_scores(
            session_id=payload.session_id,
            db=db,
        )
    except ValueError as error:
        return {
            "success": False,
            "message": str(error),
        }

    # STEP 2 -> 5-Agent LangGraph Recommendation Pipeline & Checkout Persistence
    try:
        final_recommendations = execute_recommendation_pipeline(
            db=db,
            session_id=payload.session_id,
            current_user=current_user,
            accord_scores=accord_scores,
        )
    except Exception as error:
        return {
            "success": False,
            "message": f"Recommendation Pipeline failed: {str(error)}",
        }

    session.current_stage = "cart"
    db.commit()

    return {
        "success": True,
        "message": final_recommendations,
    }
