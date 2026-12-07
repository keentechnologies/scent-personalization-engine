"""Comprehensive test suite for Agent 2: Emotional Intent.

Tests:
1. Deterministic Mapper (Support score calculation and routing lookup via CSVs).
2. Agent 2 Node execution (Skill instruction loading, profile generation, heading validation).
"""

import json
import sys
from pathlib import Path

# Add backend directory to sys.path so app.* imports work in all test runners
BACKEND_DIR = Path(__file__).resolve().parents[5]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

try:
    from app.services.recommendation.pipeline.agents.agent_2_emotional_intent.mapper import Agent2Mapper
    from app.services.recommendation.pipeline.agents.agent_2_emotional_intent.node import (
        node_emotional_intent,
        validate_emotional_intent_markdown,
    )
except ImportError:
    from mapper import Agent2Mapper
    from node import node_emotional_intent, validate_emotional_intent_markdown


def test_agent_2_mapper():
    print("=" * 70)
    print("🧪 1. Testing Agent 2 Deterministic Mapper (Support Scores & Routing)")
    print("=" * 70)

    mapper = Agent2Mapper()

    # Sample user inputs (Alice Smith: high Minimalist, high Power Player)
    personality_scores = {
        "minimalist_professional": 80.0,
        "power_player": 70.0,
        "romantic_charmer": 30.0,
        "playful_energiser": 50.0,
        "comfort_seeker": 40.0,
    }
    selected_descriptives = ["professional", "confident", "refined", "approachable"]

    prepared_input = mapper.prepare_input(
        request_id="TEST_ALICE_001",
        selected_descriptives=selected_descriptives,
        personality_scores=personality_scores,
    )

    print("\n✓ Prepared Canonical Perception Descriptives:")
    print(json.dumps(prepared_input, indent=2))

    # Assertions
    prof = next(d for d in prepared_input["perception_descriptives"] if d["descriptive"] == "professional")
    # (80 * 0.65) + (70 * 0.35) = 52.0 + 24.5 = 76.5
    assert prof["support_score"] == 76.5, f"Expected 76.5, got {prof['support_score']}"
    assert prof["classification"] == "reinforcement_emotion"
    assert prof["question_assignment"] == "external_perception"

    conf = next(d for d in prepared_input["perception_descriptives"] if d["descriptive"] == "confident")
    # (70 * 0.8) + (80 * 0.2) = 56.0 + 16.0 = 72.0
    assert conf["support_score"] == 72.0, f"Expected 72.0, got {conf['support_score']}"
    assert conf["classification"] == "supporting_emotion"
    assert conf["question_assignment"] == "both"

    print("\n✅ Mapper Test Passed: Mathematical scores and routing match CSV definitions exactly!")
    return prepared_input


def test_agent_2_node(prepared_input):
    print("\n" + "=" * 70)
    print("🧪 2. Testing Agent 2 LangGraph Node Execution")
    print("=" * 70)

    initial_state = {
        "request_id": prepared_input["request_id"],
        "input_json": prepared_input,
        "completed_steps": [],
        "errors": [],
    }

    print("\n▶️  Executing Agent 2 Node...")
    result = node_emotional_intent(initial_state)

    emotional_intent_md = result.get("emotional_intent_md", "")
    completed_steps = result.get("completed_steps", [])

    assert bool(emotional_intent_md), "Expected emotional_intent_md to be non-empty"
    assert "emotional_intent" in completed_steps, "Expected 'emotional_intent' in completed_steps"

    # Validate strict heading structure
    validate_emotional_intent_markdown(emotional_intent_md)
    print("✅ Markdown validation passed: All required headings present!")

    print("\n" + "=" * 70)
    print("📄 Generated emotional_intent.md Content:")
    print("=" * 70)
    print(emotional_intent_md)
    print("=" * 70)


if __name__ == "__main__":
    prepared = test_agent_2_mapper()
    test_agent_2_node(prepared)
