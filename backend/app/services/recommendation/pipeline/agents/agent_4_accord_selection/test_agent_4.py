"""Comprehensive test suite for Agent 4: Accord Selection.

Tests:
1. Knowledge Loader: Inventory indexing, Accord Brief resolution, and instruction bundling.
2. Markdown Validator: Schema checks, role counting (exactly 1 Core), and shortlist compliance.
3. Live LangGraph Node execution with OpenAI (gpt-4o) using realistic upstream inputs.
"""

import sys
from pathlib import Path

# Add backend directory to sys.path so app.* imports work in all test runners
BACKEND_DIR = Path(__file__).resolve().parents[5]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

try:
    from app.services.recommendation.pipeline.agents.agent_4_accord_selection.loader import (
        AccordKnowledgeLoader,
    )
    from app.services.recommendation.pipeline.agents.agent_4_accord_selection.node import (
        node_accord_selection,
        run_accord_selection_agent,
        validate_accord_selection_markdown,
    )
except ImportError:
    from loader import AccordKnowledgeLoader
    from node import (
        node_accord_selection,
        run_accord_selection_agent,
        validate_accord_selection_markdown,
    )


SAMPLE_OLFACTORY_DIRECTIONS = """# Olfactory Directions

## Direction 1: Executive Clarity

### Main Idea
Enhancing the wearer's executive presence by emphasizing crisp clarity and composure.

### Overall Feel
Crisp and clear, embodying understated elegance.

### How It Should Make the Wearer Feel
Deeply centered, focused, and quietly confident.

### How Other People Should See the Wearer
Polished, capable, and approachable with quiet authority.

### Texture
Airy and smooth with a transparent structure.

### Attention Level and Development
Personal bubble, consistent presence without overwhelming meeting rooms.

### Why It Fits
Minimalist professional archetype in an air-conditioned office environment.

### What to Avoid
- Avoid heavy, sweet, or dense elements.
- Prevent room-filling projection.

## Direction 2: Grounded Warm Authority

### Main Idea
Reassuring presence providing emotional ease and quiet maturity.

### Overall Feel
Enveloping, smooth, and composed.

### How It Should Make the Wearer Feel
Grounded, relaxed, and secure.

### How Other People Should See the Wearer
Dependable, mature, and distinguished.

### Texture
Velvety and soft-edged.

### Attention Level and Development
Moderate presence that softly settles into intimate skin-scent.

### Why It Fits
Complements executive leadership while remaining skin-friendly.

### What to Avoid
- Harsh synthetic woods that irritate sensitive skin.

## Direction 3: Uplifting Aromatic Lift

### Main Idea
Buoyant, revitalizing concept bringing approachable energy and natural distinction.

### Overall Feel
Bright, buoyant, and subtly stimulating.

### How It Should Make the Wearer Feel
Energized, refreshed, and socially open.

### How Other People Should See the Wearer
Engaging, positive, and memorable.

### Texture
Crisp, dewy, and radiant.

### Attention Level and Development
Gentle radiant lift in the morning settling into a clean anchor.

### Why It Fits
Supports daytime client meetings without olfactory fatigue.

### What to Avoid
- Aggressive sharpness or high-intensity notes.

## Why These Three Are Different
Direction 1 prioritizes transparent discipline, Direction 2 prioritizes comforting depth, and Direction 3 prioritizes uplifting approachability.
"""

SAMPLE_SHORTLIST = [
    "BergamotBlush",
    "Vetiver",
    "SpicedWoods",
    "FloralMirage",
    "OceanBreeze",
    "AmberPatchouli",
]


def test_knowledge_loader():
    print("=" * 70)
    print("🧪 1. Testing Accord Knowledge Loader & Inventory Resolution")
    print("=" * 70)

    loader = AccordKnowledgeLoader()

    # Test inventory resolution
    name1, brief1 = loader.resolve_accord_brief("BergamotBlush")
    assert name1 == "BergamotBlush", f"Expected BergamotBlush, got {name1}"
    assert brief1 is not None and len(brief1) > 100, "Brief content missing"
    assert "Fresh / Aquatic" in brief1 or "citrus" in brief1.lower()

    # Test case-insensitivity and formatting resilience
    name2, brief2 = loader.resolve_accord_brief("rose_and_dew")
    assert "rose" in name2.lower()
    assert brief2 is not None

    # Test shortlist briefs bundle
    bundle = loader.load_briefs_for_shortlist(SAMPLE_SHORTLIST)
    assert "ACCORD BRIEF: BergamotBlush" in bundle
    assert "ACCORD BRIEF: Vetiver" in bundle

    # Test skill instructions bundle
    skill_bundle = loader.load_full_skill_instructions()
    assert len(skill_bundle) > 5000
    assert "accord-selection" in skill_bundle
    assert "primary_accord_roles.md" in skill_bundle or "core" in skill_bundle.lower()

    print("✓ Successfully resolved accord briefs and loaded knowledge base.")
    print("✅ Knowledge Loader Test Passed!\n")


def test_validator_rules():
    print("=" * 70)
    print("🧪 2. Testing Validator Rules (1 Core, 3 slots, Shortlist lock)")
    print("=" * 70)

    valid_md = """# Accord Selection

## Direction 1: Executive Clarity
### Ideal Role Architecture
#### Role 1 — Core
Required Function: Transparent focus
#### Role 2 — Support
Required Function: Grounding
#### Role 3 — Modifier
Required Function: Softening

### Selected Accords
#### Accord 1: BergamotBlush
- Primary Role: Core
- Secondary Functions: lift
- Why Selected: Matches clarity
- Must Contribute: Freshness
- Must Not Do: No sharpness
- Interaction With Other Accords: Seamless

#### Accord 2: Vetiver
- Primary Role: Support
- Secondary Functions: anchor
- Why Selected: Clean earthy base
- Must Contribute: Longevity
- Must Not Do: No heavy smoke
- Interaction With Other Accords: Grounding

#### Accord 3: OceanBreeze
- Primary Role: Modifier
- Secondary Functions: texture
- Why Selected: Adds airiness
- Must Contribute: Lightness
- Must Not Do: No aquatic harshness
- Interaction With Other Accords: Bridges top to base

### Composition Logic
Balanced composed trio.
### Direction Fidelity
- Main Idea: Maintained
### Compromises or Gaps
None.
### Handoff to Proportion Agent
- Must Preserve: BergamotBlush as Core.

---

## Direction 2: Grounded Warm Authority
### Selected Accords
#### Accord 1: SpicedWoods
- Primary Role: Core
#### Accord 2: AmberPatchouli
- Primary Role: Support
#### Accord 3: BergamotBlush
- Primary Role: Modifier

---

## Direction 3: Uplifting Aromatic Lift
### Selected Accords
#### Accord 1: FloralMirage
- Primary Role: Core
#### Accord 2: Vetiver
- Primary Role: Support
#### Accord 3: OceanBreeze
- Primary Role: Modifier

---

## Cross-Direction Validation
- Direction 1: 3 slots / exactly 1 Core
- Direction 2: 3 slots / exactly 1 Core
- Direction 3: 3 slots / exactly 1 Core
"""

    selections = validate_accord_selection_markdown(valid_md, SAMPLE_SHORTLIST)
    assert len(selections) == 3
    print("✓ Valid document passed validation.")

    # Test invalid: Missing Core (two supports, one modifier)
    invalid_core_md = valid_md.replace("#### Accord 1: BergamotBlush\n- Primary Role: Core", "#### Accord 1: BergamotBlush\n- Primary Role: Support")
    try:
        validate_accord_selection_markdown(invalid_core_md, SAMPLE_SHORTLIST)
        assert False, "Should have failed for missing Core"
    except ValueError as e:
        print(f"✓ Successfully caught invalid Core count: {e}")

    # Test invalid: Accord outside shortlist
    invalid_shortlist_md = valid_md.replace("BergamotBlush", "ChocolateCreme")
    try:
        validate_accord_selection_markdown(invalid_shortlist_md, SAMPLE_SHORTLIST)
        assert False, "Should have failed for accord outside shortlist"
    except ValueError as e:
        print(f"✓ Successfully caught out-of-shortlist accord: {e}")

    print("✅ Validator Tests Passed!\n")


def test_agent_4_live_execution():
    print("=" * 70)
    print("🧪 3. Testing Agent 4 Live Execution via LangGraph Node")
    print("=" * 70)

    state = {
        "request_id": "TEST_AGENT4_001",
        "olfactory_directions_md": SAMPLE_OLFACTORY_DIRECTIONS,
        "shortlisted_accords": SAMPLE_SHORTLIST,
        "completed_steps": ["target_user", "emotional_intent", "olfactory_direction"],
    }

    result = node_accord_selection(state)

    assert "accord_selection_md" in result
    assert "accord_selection" in result["completed_steps"]

    output_md = result["accord_selection_md"]
    print("\n" + "#" * 70)
    print("📄 GENERATED ACCORD SELECTION (Agent 4 Output):")
    print("#" * 70)
    print(output_md)
    print("#" * 70)

    validate_accord_selection_markdown(output_md, SAMPLE_SHORTLIST)
    print("\n✅ Agent 4 Live Execution Test Passed! 1 Core + 2 Supporting verified for all 3 directions.")


if __name__ == "__main__":
    test_knowledge_loader()
    test_validator_rules()
    test_agent_4_live_execution()
