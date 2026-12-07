"""Crafted Sprays Multi-Agent Recommendation Engine (LangGraph)."""

try:
    from app.services.recommendation.pipeline.state import RecommendationState
    from app.services.recommendation.pipeline.graph import recommendation_app
except ImportError:
    try:
        from .state import RecommendationState
        from .graph import recommendation_app
    except ImportError:
        from state import RecommendationState
        from graph import recommendation_app

__all__ = ["RecommendationState", "recommendation_app"]
