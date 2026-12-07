"""Agent 5: Final Proportion package."""

try:
    from app.services.recommendation.pipeline.agents.agent_5_final_proportion.loader import (
        FinalProportionLoader,
    )
    from app.services.recommendation.pipeline.agents.agent_5_final_proportion.node import (
        node_final_proportion,
        run_final_proportion_agent,
        validate_final_recommendations_json,
        generate_offline_final_recommendations,
    )
except ImportError:
    from loader import FinalProportionLoader
    from node import (
        node_final_proportion,
        run_final_proportion_agent,
        validate_final_recommendations_json,
        generate_offline_final_recommendations,
    )

__all__ = [
    "FinalProportionLoader",
    "node_final_proportion",
    "run_final_proportion_agent",
    "validate_final_recommendations_json",
    "generate_offline_final_recommendations",
]
