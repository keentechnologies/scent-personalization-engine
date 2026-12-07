"""Comprehensive test suite for Agent 1: Target User.

Tests:
1. Deterministic Mapper (CSV lookups for personality, occasions, climate, sensitivities).
2. Agent 1 Node execution (Skill instruction loading, profile generation, heading validation).
"""

import json
import sys
from pathlib import Path

# Add backend directory to sys.path so app.* imports work in all test runners
BACKEND_DIR = Path(__file__).resolve().parents[5]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

try:
    from app.services.recommendation.pipeline.agents.agent_1_target_user.mapper import Agent1Mapper
    from app.services.recommendation.pipeline.agents.agent_1_target_user.node import (
        node_target_user,
        validate_target_user_markdown,
    )
except ImportError:
    from mapper import Agent1Mapper
    from node import node_target_user, validate_target_user_markdown


def test_agent_1_mapper():
    print("=" * 70)
    print("🧪 1. Testing Agent 1 Deterministic Mapper (CSV Lookups)")
    print("=" * 70)

    mapper = Agent1Mapper()

    # Sample user answers (e.g. Alice Smith)
    scores = {
        "minimalist_professional": 80.0,
        "power_player": 70.0,
        "romantic_charmer": 30.0,
        "playful_energiser": 50.0,
        "comfort_seeker": 40.0,
    }
    occasions = ["office_work", "daily_wear"]
    climate = {"temperature": "warm", "humidity": "humid", "rain": "low"}
    sensitivities = {"skin_sensitivity": True, "migraine": False}

    prepared_input = mapper.prepare_input(
        request_id="TEST_ALICE_001",
        personality_scores=scores,
        occasions=occasions,
        climate=climate,
        sensitivities=sensitivities,
    )

    print("\n✓ Prepared Canonical Input Payload:")
    print(json.dumps(prepared_input, indent=2))

    # Assertions
    minimalist = next(p for p in prepared_input["personality"] if p["personality_type"] == "minimalist_professional")
    assert minimalist["score_bucket"] == "strong", f"Expected 'strong', got {minimalist['score_bucket']}"
    assert "composed, polished" in minimalist["mapped_interpretation"], "Unexpected interpretation text"

    office = next(o for o in prepared_input["occasions"] if o["occasion"] == "office_work")
    assert "workplace" in office["where_worn"].lower(), "Unexpected where_worn mapping"
    assert office["refresh_allowed"] is True, "Expected refresh_allowed to be True for office_work"

    skin = prepared_input["sensitivity"]["skin_sensitivity"]
    assert skin["value"] is True
    assert "reports skin sensitivity" in skin["agent_context"].lower()

    print("\n✅ Mapper Test Passed: All 5 CSV mappings resolved correctly!")
    return prepared_input


def test_agent_1_node(prepared_input):
    print("\n" + "=" * 70)
    print("🧪 2. Testing Agent 1 LangGraph Node Execution")
    print("=" * 70)

    initial_state = {
        "request_id": prepared_input["request_id"],
        "input_json": prepared_input,
        "completed_steps": [],
        "errors": [],
    }

    print("\n▶️  Executing Agent 1 Node...")
    result = node_target_user(initial_state)

    target_user_md = result.get("target_user_md", "")
    completed_steps = result.get("completed_steps", [])

    assert bool(target_user_md), "Expected target_user_md to be non-empty"
    assert "target_user" in completed_steps, "Expected 'target_user' in completed_steps"

    # Validate strict heading structure
    validate_target_user_markdown(target_user_md)
    print("✅ Markdown validation passed: All 5 required headings present!")

    print("\n" + "=" * 70)
    print("📄 Generated target_user.md Content:")
    print("=" * 70)
    print(target_user_md)
    print("=" * 70)


if __name__ == "__main__":
    prepared = test_agent_1_mapper()
    test_agent_1_node(prepared)
