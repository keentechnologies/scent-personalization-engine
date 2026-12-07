"""Comprehensive test suite for Agent 3: Olfactory Direction.

Tests:
1. Loading the skill instructions and references into a single unified bundle.
2. Output markdown validation on schema compliance (3 distinct directions, all required subsections).
3. Live end-to-end LLM execution of Agent 3 using realistic upstream Agent 1 and Agent 2 inputs.
"""

import sys
from pathlib import Path

# Add backend directory to sys.path so app.* imports work in all test runners
BACKEND_DIR = Path(__file__).resolve().parents[5]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

try:
    from app.services.recommendation.pipeline.agents.agent_3_olfactory_direction.node import (
        load_olfactory_direction_skill,
        node_olfactory_direction,
        run_olfactory_direction_agent,
        validate_olfactory_directions_markdown,
    )
except ImportError:
    from node import (
        load_olfactory_direction_skill,
        node_olfactory_direction,
        run_olfactory_direction_agent,
        validate_olfactory_directions_markdown,
    )


# Realistic upstream outputs from Agent 1 and Agent 2
SAMPLE_TARGET_USER_MD = """# Target User Profile

## Core Personality Archetype
- Primary: Minimalist Professional (Score: 80.0%)
- Secondary: Power Player (Score: 70.0%)
- Profile: Highly organized, methodical, and results-driven with an executive presence.

## Lifestyle & Wearing Context
- Primary Setting: Modern corporate office with air conditioning.
- Secondary Setting: Executive meetings, professional networking events.
- Schedule: Long workday (8-10 hours) requiring consistent, dependable performance without overwhelming colleagues in meeting rooms.

## Environmental & Climate Constraints
- Climate: Warm and temperate indoor climate.
- Humidity: Moderate.
- Constraint Rule: Scent must remain transparent, airy, and non-cloying under warm ambient conditions.

## Sensitivity & Safety Boundaries
- Sensitivity Level: Mild fragrance sensitivity reported around intense white florals and heavy animalic notes.
- Boundary: Keep overall projection to personal bubble (arm's length). Avoid oppressive, room-filling sillage.

## Olfactory Implication Summary
- Scent should reflect crisp composure, understated elegance, and executive clarity. Heavy sweet notes and dense gourmands are strictly contraindicated.
"""

SAMPLE_EMOTIONAL_INTENT_MD = """# Emotional Intent

## Internal Emotional State
- The wearer seeks to feel focused, deeply centered, and quietly self-assured throughout demanding workdays.
- Needs an emotional foundation of calm clarity that prevents stress buildup during high-stakes presentations.

## External Social Perception
- Desired Perception: Polished, highly capable, trustworthy, and approachable.
- The fragrance should communicate quiet authority without seeming cold, aloof, or intimidating.

## Emotional Bridge & Harmony
- Bridges internal focus with external approachability: crisp, transparent structure at the opening provides mental acuity, transitioning into a soothing, grounded base that welcomes conversation.
"""


def test_load_skill_instructions():
    print("=" * 70)
    print("🧪 1. Testing Skill and Reference Loading")
    print("=" * 70)

    skill_bundle = load_olfactory_direction_skill()
    assert len(skill_bundle) > 2000, f"Expected comprehensive skill bundle, got length {len(skill_bundle)}"
    assert "olfactory-direction" in skill_bundle
    assert "01_understand_the_brief.md" in skill_bundle
    assert "06_output_format_and_checks.md" in skill_bundle

    print(f"✓ Successfully loaded skill bundle ({len(skill_bundle)} characters across all references).")
    print("✅ Skill Loading Test Passed!\n")


def test_validation_logic():
    print("=" * 70)
    print("🧪 2. Testing Validation Function")
    print("=" * 70)

    # Valid dummy document
    valid_doc = """# Olfactory Directions

## Direction 1: Focused Executive Clarity
### Main Idea
Prioritize structured discipline.
### Overall Feel
Crisp, clean, and transparent.
### How It Should Make the Wearer Feel
Grounded and focused.
### How Other People Should See the Wearer
Composed and capable.
### Texture
Lightweight and smooth.
### Attention Level and Development
Subtle presence across 8 hours.
### Why It Fits
Matches office setting.
### What to Avoid
- Cloying sweetness.

## Direction 2: Grounded Warm Authority
### Main Idea
Prioritize warmth and reassurance.
### Overall Feel
Velvety and welcoming.
### How It Should Make the Wearer Feel
Secure and self-assured.
### How Other People Should See the Wearer
Trustworthy and approachable.
### Texture
Soft-edged and deep.
### Attention Level and Development
Intimate sillage that softens gently.
### Why It Fits
Builds executive warmth without intimidation.
### What to Avoid
- Harsh synthetics.

## Direction 3: Radiant Modern Lift
### Main Idea
Prioritize approachable energy.
### Overall Feel
Buoyant and lively.
### How It Should Make the Wearer Feel
Refreshed and socially open.
### How Other People Should See the Wearer
Dynamic and charismatic.
### Texture
Crisp and dewy.
### Attention Level and Development
Bright opening settling into clean skin-scent.
### Why It Fits
Enhances daytime engagement.
### What to Avoid
- High-intensity sharp citrus.

## Why These Three Are Different
Direction 1 prioritizes structured focus, Direction 2 prioritizes warm authority, and Direction 3 prioritizes refreshing approachability.
"""

    validate_olfactory_directions_markdown(valid_doc)
    print("✓ Valid document passed validation without error.")

    # Test invalid document (missing a direction)
    invalid_doc = valid_doc.replace("## Direction 3:", "## Ignored:")
    try:
        validate_olfactory_directions_markdown(invalid_doc)
        assert False, "Should have raised ValueError for missing Direction 3"
    except ValueError as e:
        print(f"✓ Successfully caught invalid doc missing Direction 3: {e}")

    print("✅ Validation Tests Passed!\n")


def test_agent_3_live_execution():
    print("=" * 70)
    print("🧪 3. Testing Agent 3 Live Execution via LangGraph Node")
    print("=" * 70)

    state = {
        "request_id": "TEST_AGENT3_001",
        "target_user_md": SAMPLE_TARGET_USER_MD,
        "emotional_intent_md": SAMPLE_EMOTIONAL_INTENT_MD,
        "completed_steps": ["target_user", "emotional_intent"],
    }

    result = node_olfactory_direction(state)

    assert "olfactory_directions_md" in result, "Missing olfactory_directions_md in return state"
    assert "olfactory_direction" in result["completed_steps"], "completed_steps not updated"

    md_output = result["olfactory_directions_md"]
    print("\n" + "#" * 70)
    print("📄 GENERATED OLFACTORY DIRECTIONS (Agent 3 Output):")
    print("#" * 70)
    print(md_output)
    print("#" * 70)

    validate_olfactory_directions_markdown(md_output)
    print("\n✅ Agent 3 Live Execution Test Passed! Generated 3 compliant, distinct directions.")


if __name__ == "__main__":
    test_load_skill_instructions()
    test_validation_logic()
    test_agent_3_live_execution()
