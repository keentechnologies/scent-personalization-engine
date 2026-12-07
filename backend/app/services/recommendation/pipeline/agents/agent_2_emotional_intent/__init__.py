"""Agent 2: Emotional Intent package."""

try:
    from app.services.recommendation.pipeline.agents.agent_2_emotional_intent.mapper import Agent2Mapper
    from app.services.recommendation.pipeline.agents.agent_2_emotional_intent.node import (
        node_emotional_intent,
        run_emotional_intent_agent,
        validate_emotional_intent_markdown,
    )
except ImportError:
    from mapper import Agent2Mapper
    from node import (
        node_emotional_intent,
        run_emotional_intent_agent,
        validate_emotional_intent_markdown,
    )

__all__ = [
    "Agent2Mapper",
    "node_emotional_intent",
    "run_emotional_intent_agent",
    "validate_emotional_intent_markdown",
]
