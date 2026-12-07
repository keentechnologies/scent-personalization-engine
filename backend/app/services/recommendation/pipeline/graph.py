"""LangGraph StateGraph builder for Crafted Sprays Recommendation Engine."""

from __future__ import annotations

from typing import Any
from langgraph.graph import StateGraph, START, END

try:
    from app.services.recommendation.pipeline.state import RecommendationState
except ImportError:
    from state import RecommendationState


# ---------------------------------------------------------------------------
# Scaffold / Placeholder Node Functions
# (In subsequent steps, these will be replaced with real LLM agent calls)
# ---------------------------------------------------------------------------

try:
    from app.services.recommendation.pipeline.agents.agent_1_target_user.node import node_target_user
except ImportError:
    try:
        from agents.agent_1_target_user.node import node_target_user
    except ImportError:
        def node_target_user(state: RecommendationState) -> dict[str, Any]:
            return {"target_user_md": "# Target User", "completed_steps": ["target_user"]}


try:
    from app.services.recommendation.pipeline.agents.agent_2_emotional_intent.node import node_emotional_intent
except ImportError:
    try:
        from agents.agent_2_emotional_intent.node import node_emotional_intent
    except ImportError:
        def node_emotional_intent(state: RecommendationState) -> dict[str, Any]:
            return {"emotional_intent_md": "# Emotional Intent", "completed_steps": ["emotional_intent"]}


try:
    from app.services.recommendation.pipeline.agents.agent_3_olfactory_direction.node import node_olfactory_direction
except ImportError:
    try:
        from agents.agent_3_olfactory_direction.node import node_olfactory_direction
    except ImportError:
        def node_olfactory_direction(state: RecommendationState) -> dict[str, Any]:
            """Fallback placeholder if agent 3 is not found."""
            return {
                "olfactory_directions_md": "# Olfactory Directions\n\n## Direction 1: Mineral Clarity\n...",
                "completed_steps": ["olfactory_direction"],
            }


try:
    from app.services.recommendation.pipeline.agents.agent_4_accord_selection.node import node_accord_selection
except ImportError:
    try:
        from agents.agent_4_accord_selection.node import node_accord_selection
    except ImportError:
        def node_accord_selection(state: RecommendationState) -> dict[str, Any]:
            """Fallback placeholder if agent 4 is not found."""
            return {
                "accord_selection_md": "# Accord Selection\n\n## Direction 1: Mineral Clarity\n...",
                "completed_steps": ["accord_selection"],
            }


try:
    from app.services.recommendation.pipeline.agents.agent_5_final_proportion.node import node_final_proportion
except ImportError:
    try:
        from agents.agent_5_final_proportion.node import node_final_proportion
    except ImportError:
        def node_final_proportion(state: RecommendationState) -> dict[str, Any]:
            """Fallback placeholder if agent 5 is not found."""
            return {
                "final_recommendations": {"request_id": "MOCK", "recommendations": []},
                "completed_steps": ["final_proportion"],
                "status": "completed",
            }


# ---------------------------------------------------------------------------
# Graph Construction
# ---------------------------------------------------------------------------

def create_recommendation_graph():
    """Constructs and returns the compiled LangGraph workflow."""
    builder = StateGraph(RecommendationState)

    # 1. Register all 5 Agent Nodes
    builder.add_node("target_user", node_target_user)
    builder.add_node("emotional_intent", node_emotional_intent)
    builder.add_node("olfactory_direction", node_olfactory_direction)
    builder.add_node("accord_selection", node_accord_selection)
    builder.add_node("final_proportion", node_final_proportion)

    # 2. Parallel Fan-Out: START triggers both Agent 1 & Agent 2 simultaneously
    builder.add_edge(START, "target_user")
    builder.add_edge(START, "emotional_intent")

    # 3. Fan-In: Olfactory Direction waits for both Agent 1 & Agent 2 to finish
    builder.add_edge("target_user", "olfactory_direction")
    builder.add_edge("emotional_intent", "olfactory_direction")

    # 4. Sequential flow through Material Selection & Formulation
    builder.add_edge("olfactory_direction", "accord_selection")
    builder.add_edge("accord_selection", "final_proportion")
    builder.add_edge("final_proportion", END)

    return builder.compile()


recommendation_app = create_recommendation_graph()
