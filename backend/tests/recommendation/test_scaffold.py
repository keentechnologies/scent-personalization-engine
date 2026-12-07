"""Verification script to test the backend LangGraph scaffold execution."""

import json
import sys
from pathlib import Path

# Add backend directory to sys.path so app.* imports work both locally and in Docker
BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

try:
    from app.services.recommendation.pipeline.graph import recommendation_app
except ImportError:
    from graph import recommendation_app


def run_scaffold_test():
    print("=" * 70)
    print("🧪 Running Backend LangGraph Scaffold Verification Test")
    print("=" * 70)

    # 1. Prepare sample initial state
    sample_initial_state = {
        "request_id": "TEST_CASE_001",
        "session_id": "123e4567-e89b-12d3-a456-426614174000",
        "input_json": {
            "personality": [{"personality_type": "minimalist_professional", "score": 85.0}],
            "perception_descriptives": [
                {
                    "descriptive": "professional",
                    "support_score": 76.5,
                    "classification": "reinforcement_emotion",
                    "question_assignment": "external_perception"
                },
                {
                    "descriptive": "confident",
                    "support_score": 72.0,
                    "classification": "supporting_emotion",
                    "question_assignment": "both"
                }
            ],
            "climate": {"temperature": "mild", "humidity": "low"},
            "sensitivities": {"migraine": False},
        },
        "shortlisted_accords": [
            "BergamotBlush",
            "Vetiver",
            "SpicedWoods",
            "FloralMirage",
            "OceanBreeze",
            "AmberPatchouli",
        ],
        "status": "initialized",
        "completed_steps": [],
        "errors": [],
    }

    print("\n▶️  Invoking LangGraph recommendation engine...")
    final_state = recommendation_app.invoke(sample_initial_state)

    print("\n" + "=" * 70)
    print("✅ LangGraph Execution Completed Successfully!")
    print("=" * 70)

    # 2. Inspect Final State Contents
    print(f"\nStatus: {final_state.get('status')}")
    print(f"Completed Steps: {final_state.get('completed_steps')}")
    print(f"Errors Logged: {final_state.get('errors')}")

    print("\n--- Output Checkpoints ---")
    print("✓ Agent 1 Target User generated:", bool(final_state.get("target_user_md")))
    print("✓ Agent 2 Emotional Intent generated:", bool(final_state.get("emotional_intent_md")))
    print("✓ Agent 3 Olfactory Directions generated:", bool(final_state.get("olfactory_directions_md")))
    print("✓ Agent 4 Accord Selection generated:", bool(final_state.get("accord_selection_md")))
    print("✓ Agent 5 Final Recommendations generated:", bool(final_state.get("final_recommendations")))

    print("\n--- Final Recommendations Preview ---")
    print(json.dumps(final_state.get("final_recommendations"), indent=2))

    # 3. Export Mermaid Graph Diagram
    print("\n" + "=" * 70)
    print("📊 LangGraph Visual Representation (Mermaid)")
    print("=" * 70)
    try:
        mermaid_syntax = recommendation_app.get_graph().draw_mermaid()
        print(mermaid_syntax)
    except Exception as e:
        print(f"Could not render mermaid: {e}")

    print("=" * 70)


if __name__ == "__main__":
    run_scaffold_test()
