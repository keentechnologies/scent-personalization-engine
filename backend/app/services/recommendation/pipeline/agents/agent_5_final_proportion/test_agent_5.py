"""Comprehensive test suite for Agent 5: Final Proportion.

Tests:
1. Taxonomy Loader: Verification of approved visual family IDs and personality tags.
2. JSON Validator: FP-001 to FP-019 checks (10.00 ml exact sum, Core role locks, enum constraints).
3. Live LangGraph Node execution with OpenAI (gpt-4o) using realistic upstream inputs.
"""

import json
import sys
from pathlib import Path

# Add backend directory to sys.path so app.* imports work in all test runners
BACKEND_DIR = Path(__file__).resolve().parents[5]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

try:
    from app.services.recommendation.pipeline.agents.agent_5_final_proportion.loader import (
        FinalProportionLoader,
    )
    from app.services.recommendation.pipeline.agents.agent_5_final_proportion.node import (
        node_final_proportion,
        run_final_proportion_agent,
        validate_final_recommendations_json,
    )
except ImportError:
    from loader import FinalProportionLoader
    from node import (
        node_final_proportion,
        run_final_proportion_agent,
        validate_final_recommendations_json,
    )


SAMPLE_ACCORD_SELECTION_MD = """# Accord Selection

## Direction 1: Executive Clarity

### Ideal Role Architecture
#### Role 1 — Core
Required Function: Crisp, transparent citrus-tea presence.
#### Role 2 — Support
Required Function: Airy open texture.
#### Role 3 — Modifier
Required Function: Earthy grounding.

### Selected Accords
#### Accord 1: BergamotBlush
- Primary Role: Core
- Secondary Functions: lift, texture
- Why Selected: Central polished identity.
- Must Contribute: Executive clarity.
- Must Not Do: Do not turn into sharp cologne.
- Interaction With Other Accords: Seamless.

#### Accord 2: OceanBreeze
- Primary Role: Support
- Secondary Functions: diffusion
- Why Selected: Adds breezy airiness.
- Must Contribute: Lightweight sillage.
- Must Not Do: Do not overpower core.
- Interaction With Other Accords: Softens edges.

#### Accord 3: Vetiver
- Primary Role: Modifier
- Secondary Functions: anchor
- Why Selected: Restrained dry woodiness.
- Must Contribute: 8-hour longevity.
- Must Not Do: Do not introduce heavy smoke.
- Interaction With Other Accords: Grounds composition.

---

## Direction 2: Grounded Warm Authority

### Selected Accords
#### Accord 1: AmberPatchouli
- Primary Role: Core
#### Accord 2: SpicedWoods
- Primary Role: Support
#### Accord 3: Vetiver
- Primary Role: Modifier

---

## Direction 3: Uplifting Aromatic Lift

### Selected Accords
#### Accord 1: BergamotBlush
- Primary Role: Core
#### Accord 2: OceanBreeze
- Primary Role: Support
#### Accord 3: FloralMirage
- Primary Role: Modifier

---

## Cross-Direction Validation
- Direction 1: 3 slots / exactly 1 Core / resolved
- Direction 2: 3 slots / exactly 1 Core / resolved
- Direction 3: 3 slots / exactly 1 Core / resolved
"""


def test_taxonomy_loader():
    print("=" * 70)
    print("🧪 1. Testing Taxonomy Enums & Instruction Bundling")
    print("=" * 70)

    loader = FinalProportionLoader()
    assert "fresh_woody" in loader.approved_visual_families
    assert "fresh_citrus" in loader.approved_visual_families
    assert "oriental_dark" in loader.approved_visual_families

    assert "confident" in loader.approved_personality_tags
    assert "professional" in loader.approved_personality_tags
    assert "refined" in loader.approved_personality_tags

    bundle = loader.load_full_skill_instructions()
    assert len(bundle) > 5000
    assert "final-proportion" in bundle
    assert "10.00" in bundle

    print(f"✓ Verified {len(loader.approved_visual_families)} visual families and {len(loader.approved_personality_tags)} personality tags.")
    print("✅ Taxonomy Loader Test Passed!\n")


def test_json_validation():
    print("=" * 70)
    print("🧪 2. Testing 10.00 ml Formulation & Schema Validation")
    print("=" * 70)

    valid_payload = {
        "request_id": "TEST_CASE_001",
        "recommendations": [
            {
                "id": "rec_01",
                "rank": 1,
                "accord_1_nm": "BergamotBlush",
                "accord_1_role": "core",
                "accord_1_ml": 5.2,
                "accord_2_nm": "OceanBreeze",
                "accord_2_role": "support",
                "accord_2_ml": 3.0,
                "accord_3_nm": "Vetiver",
                "accord_3_role": "modifier",
                "accord_3_ml": 1.8,
                "total_accord_ml": 10.0,
                "match_score": 94,
                "name": "Quiet Tailored Woods",
                "short_description": "Crisp and polished with a clean woody anchor.",
                "fragrance_family": "Refined Fresh Woods",
                "visual_family_id": "fresh_woody",
                "personality_tags": ["confident", "professional", "refined"]
            },
            {
                "id": "rec_02",
                "rank": 2,
                "accord_1_nm": "AmberPatchouli",
                "accord_1_role": "core",
                "accord_1_ml": 5.0,
                "accord_2_nm": "SpicedWoods",
                "accord_2_role": "support",
                "accord_2_ml": 3.2,
                "accord_3_nm": "Vetiver",
                "accord_3_role": "modifier",
                "accord_3_ml": 1.8,
                "total_accord_ml": 10.0,
                "match_score": 88,
                "name": "Resinous Warmth",
                "short_description": "Enveloping and smooth with distinguished maturity.",
                "fragrance_family": "Warm Amber Woods",
                "visual_family_id": "amber_warm",
                "personality_tags": ["grounded", "sophisticated", "warm"]
            },
            {
                "id": "rec_03",
                "rank": 3,
                "accord_1_nm": "BergamotBlush",
                "accord_1_role": "core",
                "accord_1_ml": 4.8,
                "accord_2_nm": "OceanBreeze",
                "accord_2_role": "support",
                "accord_2_ml": 3.0,
                "accord_3_nm": "FloralMirage",
                "accord_3_role": "modifier",
                "accord_3_ml": 2.2,
                "total_accord_ml": 10.0,
                "match_score": 83,
                "name": "Dewed Lift",
                "short_description": "Buoyant energy with an engaging daytime presence.",
                "fragrance_family": "Fresh Floral Woods",
                "visual_family_id": "fresh_floral",
                "personality_tags": ["energetic", "approachable", "modern"]
            }
        ]
    }

    validate_final_recommendations_json(valid_payload, "TEST_CASE_001")
    print("✓ Valid JSON passed validation without error.")

    # Test invalid: volume does not sum to 10.00 ml
    bad_vol = json.loads(json.dumps(valid_payload))
    bad_vol["recommendations"][0]["accord_1_ml"] = 4.0  # Sum is now 4.0 + 3.0 + 1.8 = 8.8
    try:
        validate_final_recommendations_json(bad_vol, "TEST_CASE_001")
        assert False, "Should have failed for invalid volume sum"
    except ValueError as e:
        print(f"✓ Caught invalid volume sum: {e}")

    # Test invalid: missing core role
    bad_role = json.loads(json.dumps(valid_payload))
    bad_role["recommendations"][0]["accord_1_role"] = "support"  # Now 0 cores
    try:
        validate_final_recommendations_json(bad_role, "TEST_CASE_001")
        assert False, "Should have failed for missing Core"
    except ValueError as e:
        print(f"✓ Caught missing Core role: {e}")

    print("✅ JSON Validation Tests Passed!\n")


def test_agent_5_live_execution():
    print("=" * 70)
    print("🧪 3. Testing Agent 5 Live Execution via LangGraph Node")
    print("=" * 70)

    state = {
        "request_id": "TEST_CASE_001",
        "accord_selection_md": SAMPLE_ACCORD_SELECTION_MD,
        "completed_steps": ["target_user", "emotional_intent", "olfactory_direction", "accord_selection"],
    }

    result = node_final_proportion(state)

    assert "final_recommendations" in result
    assert "final_proportion" in result["completed_steps"]
    assert result["status"] == "completed"

    output_json = result["final_recommendations"]
    print("\n" + "#" * 70)
    print("📄 GENERATED FINAL RECOMMENDATIONS (Agent 5 Output):")
    print("#" * 70)
    print(json.dumps(output_json, indent=2))
    print("#" * 70)

    validate_final_recommendations_json(output_json, "TEST_CASE_001")
    print("\n✅ Agent 5 Live Execution Test Passed! 10.00 ml formulas & metadata strictly validated.")


if __name__ == "__main__":
    test_taxonomy_loader()
    test_json_validation()
    test_agent_5_live_execution()
