"""Agent 1: Target User package."""

try:
    from app.services.recommendation.pipeline.agents.agent_1_target_user.mapper import Agent1Mapper
    from app.services.recommendation.pipeline.agents.agent_1_target_user.node import (
        node_target_user,
        run_target_user_agent,
        validate_target_user_markdown,
    )
except ImportError:
    from mapper import Agent1Mapper
    from node import (
        node_target_user,
        run_target_user_agent,
        validate_target_user_markdown,
    )

__all__ = [
    "Agent1Mapper",
    "node_target_user",
    "run_target_user_agent",
    "validate_target_user_markdown",
]
