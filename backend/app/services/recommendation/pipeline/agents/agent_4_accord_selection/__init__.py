"""Agent 4: Accord Selection package."""

try:
    from app.services.recommendation.pipeline.agents.agent_4_accord_selection.loader import (
        AccordKnowledgeLoader,
    )
    from app.services.recommendation.pipeline.agents.agent_4_accord_selection.node import (
        node_accord_selection,
        run_accord_selection_agent,
        validate_accord_selection_markdown,
        generate_offline_accord_selection,
    )
except ImportError:
    from loader import AccordKnowledgeLoader
    from node import (
        node_accord_selection,
        run_accord_selection_agent,
        validate_accord_selection_markdown,
        generate_offline_accord_selection,
    )

__all__ = [
    "AccordKnowledgeLoader",
    "node_accord_selection",
    "run_accord_selection_agent",
    "validate_accord_selection_markdown",
    "generate_offline_accord_selection",
]
