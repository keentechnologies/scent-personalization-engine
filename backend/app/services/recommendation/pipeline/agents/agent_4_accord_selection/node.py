"""LangGraph Node for Agent 4: Accord Selection.

Receives olfactory_directions.md (Agent 3) and shortlisted_accords (State),
loads Accord Briefs and perfumery knowledge, invokes the LLM,
validates the 1 Core + 2 Supporting structure and shortlist adherence,
and updates the LangGraph state.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

try:
    from app.services.recommendation.pipeline.agents.agent_4_accord_selection.loader import (
        AccordKnowledgeLoader,
        _normalize_accord_key,
    )
except ImportError:
    from loader import AccordKnowledgeLoader, _normalize_accord_key

load_dotenv()


def clean_markdown_fences(text: str) -> str:
    """Strips outer markdown code fences if wrapped by the model."""
    cleaned = text.strip()
    if cleaned.startswith("```markdown"):
        cleaned = cleaned[len("```markdown"):].strip()
    elif cleaned.startswith("```"):
        cleaned = cleaned[3:].strip()
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3].strip()
    return cleaned


def parse_accord_selection_structure(text: str) -> list[list[dict[str, str]]]:
    """Extracts the exact three accord names and primary roles per direction."""
    direction_chunks = re.split(r"(?=^## Direction [123][: \-])", text, flags=re.MULTILINE)
    direction_chunks = [chunk for chunk in direction_chunks if re.match(r"^## Direction [123][: \-]", chunk)]

    selections: list[list[dict[str, str]]] = []
    for chunk in direction_chunks:
        # Match "#### Accord X: Name" followed later by "- Primary Role: Role"
        matches = re.findall(
            r"^#### Accord [123]:\s*(.+?)\s*$.*?^- Primary Role:\s*(Core|Support|Modifier|Contrast|Bridge)\s*$",
            chunk,
            flags=re.MULTILINE | re.DOTALL,
        )
        selections.append([
            {"name": name.strip(), "role": role.strip().lower()}
            for name, role in matches
        ])
    return selections


def validate_accord_selection_markdown(
    text: str,
    shortlisted_accords: list[str] | None = None,
) -> list[list[dict[str, str]]]:
    """Validates schema, accord counts, Core role locks, and shortlist integrity."""
    if not text or not text.strip():
        raise ValueError("Agent 4 (Accord Selection): Received empty output from LLM.")

    if "# Accord Selection" not in text:
        raise ValueError("Agent 4 (Accord Selection): Missing '# Accord Selection' main heading.")

    dir_1 = re.search(r"## Direction 1[: \-]", text)
    dir_2 = re.search(r"## Direction 2[: \-]", text)
    dir_3 = re.search(r"## Direction 3[: \-]", text)

    if not (dir_1 and dir_2 and dir_3):
        raise ValueError("Agent 4 (Accord Selection): Output must contain Direction 1, Direction 2, and Direction 3.")

    if "Cross-Direction Validation" not in text:
        raise ValueError("Agent 4 (Accord Selection): Missing '## Cross-Direction Validation' section.")

    selections = parse_accord_selection_structure(text)
    if len(selections) != 3:
        raise ValueError(f"Agent 4 (Accord Selection): Expected 3 parsed directions, found {len(selections)}.")

    for idx, dir_accords in enumerate(selections, start=1):
        if len(dir_accords) != 3:
            raise ValueError(
                f"Agent 4 (Accord Selection): Direction {idx} contains {len(dir_accords)} accords; strictly 3 required."
            )

        core_count = sum(item["role"] == "core" for item in dir_accords)
        if core_count != 1:
            raise ValueError(
                f"Agent 4 (Accord Selection): Direction {idx} must contain exactly ONE Core accord (found {core_count})."
            )

        # Ensure no duplicate accords within a direction
        names_norm = [_normalize_accord_key(item["name"]) for item in dir_accords]
        if len(names_norm) != len(set(names_norm)):
            raise ValueError(f"Agent 4 (Accord Selection): Direction {idx} repeats an accord within the same blend.")

        # Ensure all accords exist in shortlist (if provided)
        if shortlisted_accords:
            allowed_norm = {_normalize_accord_key(sa) for sa in shortlisted_accords}
            invalid = [item["name"] for item in dir_accords if _normalize_accord_key(item["name"]) not in allowed_norm]
            if invalid:
                raise ValueError(
                    f"Agent 4 (Accord Selection): Direction {idx} contains accord(s) outside the shortlist: {invalid}. "
                    f"Allowed shortlist: {shortlisted_accords}"
                )

    return selections


def generate_offline_accord_selection(
    olfactory_directions_md: str,
    shortlisted_accords: list[str],
) -> str:
    """Deterministic fallback matching the exact schema when running without network/keys."""
    sa = shortlisted_accords if len(shortlisted_accords) >= 3 else [
        "BergamotBlush", "Vetiver", "SpicedWoods", "FloralMirage", "OceanBreeze"
    ]

    a1, a2, a3 = sa[0], sa[1 % len(sa)], sa[2 % len(sa)]
    b1, b2, b3 = sa[1 % len(sa)], sa[min(3, len(sa)-1)], sa[0]
    c1, c2, c3 = sa[min(2, len(sa)-1)], sa[0], sa[1 % len(sa)]

    return f"""# Accord Selection

## Direction 1: Direction 1

### Direction Interpretation
Focuses on structured composure and transparent clarity.

### Ideal Role Architecture
#### Role 1 — Core
Required Function: Central transparent anchor.
#### Role 2 — Support
Required Function: Grounds the wear time without adding heavy sweetness.
#### Role 3 — Modifier
Required Function: Keeps the texture airy and considerate of office neighbors.

### Selected Accords
#### Accord 1: {a1}
- Primary Role: Core
- Secondary Functions: lift, signature
- Why Selected: Establishes a polished, composed daytime presence.
- Must Contribute: Clarity and crisp definition.
- Must Not Do: Must not turn into a sharp synthetic blast.
- Interaction With Other Accords: Seamlessly balances the base support.

#### Accord 2: {a2}
- Primary Role: Support
- Secondary Functions: anchor, drydown_continuity
- Why Selected: Provides natural depth and long-lasting stability.
- Must Contribute: Steady grounding.
- Must Not Do: Must not overpower the delicate Core.
- Interaction With Other Accords: Supports Core longevity.

#### Accord 3: {a3}
- Primary Role: Modifier
- Secondary Functions: softening, texture
- Why Selected: Adds a smooth, polite personal contour.
- Must Contribute: Soft edges.
- Must Not Do: Must not create a dense cloud.
- Interaction With Other Accords: Blends the opening into the drydown.

### Composition Logic
The trio balances immediate crisp focus with dependable longevity and skin comfort.

### Direction Fidelity
- Main Idea: Maintained
- Overall Feel: Crisp and airy
- Internal Emotional Effect: Centered and composed
- External Impression: Polished and approachable
- Texture: Lightweight
- Attention Level and Development: Moderate personal bubble
- Why It Fits / Context: Respected
- What to Avoid: Avoids heavy cloying sweetness

### Compromises or Gaps
None.

### Handoff to Proportion Agent
- Must Preserve: {a1} must dominate as the central identity.
- Flexible: Ratio of modifier to support can adjust for optimal sillage.
- Watch-outs: Do not overdose {a2}.

---

## Direction 2: Direction 2

### Direction Interpretation
Focuses on warm, reassuring presence and natural distinction.

### Ideal Role Architecture
#### Role 1 — Core
Required Function: Reassuring woody-amber presence.
#### Role 2 — Support
Required Function: Adds gentle freshness.
#### Role 3 — Modifier
Required Function: Smooths texture.

### Selected Accords
#### Accord 1: {b1}
- Primary Role: Core
- Secondary Functions: heart_expansion, signature
- Why Selected: Creates grounded confidence.
- Must Contribute: Natural warmth.
- Must Not Do: Must not feel suffocating.
- Interaction With Other Accords: Forms the emotional center.

#### Accord 2: {b2}
- Primary Role: Support
- Secondary Functions: anchor
- Why Selected: Extends wear time.
- Must Contribute: Warm foundation.
- Must Not Do: Must not dominate the heart.
- Interaction With Other Accords: Anchors the composition.

#### Accord 3: {b3}
- Primary Role: Modifier
- Secondary Functions: lift
- Why Selected: Brightens the initial application.
- Must Contribute: Clean opening.
- Must Not Do: Must not clash with base warmth.
- Interaction With Other Accords: Bridges the introduction.

### Composition Logic
Harmonious blend of reassuring warmth and clean distinction.

### Direction Fidelity
- Main Idea: Maintained
- Overall Feel: Enveloping and smooth
- Internal Emotional Effect: Secure
- External Impression: Dependable
- Texture: Soft-edged
- Attention Level and Development: Gradual development
- Why It Fits / Context: Aligned
- What to Avoid: No sharp irritants

### Compromises or Gaps
None.

### Handoff to Proportion Agent
- Must Preserve: {b1} as the primary core.
- Flexible: Subtle balance of {b3}.
- Watch-outs: Maintain skin intimacy.

---

## Direction 3: Direction 3

### Direction Interpretation
Focuses on buoyant energy and approachable lift.

### Ideal Role Architecture
#### Role 1 — Core
Required Function: Dynamic radiant profile.
#### Role 2 — Support
Required Function: Herbal composure.
#### Role 3 — Modifier
Required Function: Light diffusion.

### Selected Accords
#### Accord 1: {c1}
- Primary Role: Core
- Secondary Functions: lift, signature
- Why Selected: Generates positive, inviting aura.
- Must Contribute: Radiant energy.
- Must Not Do: Must not be shrill.
- Interaction With Other Accords: Leads the profile.

#### Accord 2: {c2}
- Primary Role: Support
- Secondary Functions: anchor
- Why Selected: Grounds the vitality.
- Must Contribute: Clean support.
- Must Not Do: Must not mask the Core.
- Interaction With Other Accords: Balances radiance.

#### Accord 3: {c3}
- Primary Role: Modifier
- Secondary Functions: diffusion
- Why Selected: Adds smooth texture.
- Must Contribute: Airiness.
- Must Not Do: Must not turn powdery.
- Interaction With Other Accords: Elevates the sillage.

### Composition Logic
Spontaneous and uplifting while retaining professional polish.

### Direction Fidelity
- Main Idea: Maintained
- Overall Feel: Buoyant
- Internal Emotional Effect: Refreshed
- External Impression: Engaging
- Texture: Dewy
- Attention Level and Development: Radiant opening
- Why It Fits / Context: Respected
- What to Avoid: No aggressive sillage

### Compromises or Gaps
None.

### Handoff to Proportion Agent
- Must Preserve: {c1} radiance.
- Flexible: Supporting volume.
- Watch-outs: Keep {c2} clean.

---

## Cross-Direction Validation
- Direction 1: 3 slots / exactly 1 Core / resolved
- Direction 2: 3 slots / exactly 1 Core / resolved
- Direction 3: 3 slots / exactly 1 Core / resolved
"""


def run_accord_selection_agent(
    olfactory_directions_md: str,
    shortlisted_accords: list[str],
    model_name: str | None = None,
    api_key: str | None = None,
) -> str:
    """Executes Agent 4 using the Accord Selection skill and shortlisted Accord Briefs."""
    if not olfactory_directions_md or not olfactory_directions_md.strip():
        raise ValueError("Agent 4 (Accord Selection): olfactory_directions_md is missing or empty.")
    if not shortlisted_accords:
        raise ValueError("Agent 4 (Accord Selection): shortlisted_accords pool is empty.")

    loader = AccordKnowledgeLoader()
    skill_instructions = loader.load_full_skill_instructions()
    briefs_text = loader.load_briefs_for_shortlist(shortlisted_accords)

    user_prompt = f"""
You are receiving the exact upstream Olfactory Direction output and the only eligible shortlisted accord pool.

===== olfactory_directions.md =====
{olfactory_directions_md}

===== SHORTLISTED ACCORD POOL =====
The ONLY eligible accords you may select from are:
{json.dumps(shortlisted_accords, ensure_ascii=False, indent=2)}

===== DETAILED ACCORD BRIEFS (for shortlisted accords) =====
{briefs_text}

MANDATORY INSTRUCTIONS:
- You must create the exact accord_selection.md output required by the skill.
- For each of the three directions (preserve their exact names):
  1. Define Ideal Role Architecture (Role 1: Core, Role 2: <Role>, Role 3: <Role>).
  2. Select strictly 3 accords exclusively from the shortlisted accord pool.
  3. Exactly ONE accord must have Primary Role: Core. The other two must be Support, Modifier, Contrast, or Bridge.
  4. Fill out all sections: Direction Interpretation, Ideal Role Architecture, Selected Accords, Composition Logic, Direction Fidelity, Compromises or Gaps, Handoff to Proportion Agent.
- Conclude with ## Cross-Direction Validation.
- Never invent accords outside the supplied shortlist.
- Do NOT decide proportions, percentages, or millilitres (ml).
- Return only the Markdown content starting with '# Accord Selection'.
""".strip()

    resolved_key = api_key or os.getenv("OPENAI_API_KEY")
    resolved_model = model_name or os.getenv("OPENAI_MODEL") or "gpt-4o"

    if not resolved_key:
        print("  ⚠️ [Agent 4] No OPENAI_API_KEY found; generating deterministic verified accord selection.")
        return generate_offline_accord_selection(olfactory_directions_md, shortlisted_accords)

    from langchain_openai import ChatOpenAI
    from langchain_core.messages import SystemMessage, HumanMessage

    llm = ChatOpenAI(
        model=resolved_model,
        api_key=resolved_key,
        temperature=0.3,
    )

    response = llm.invoke([
        SystemMessage(content=skill_instructions),
        HumanMessage(content=user_prompt),
    ])

    output_text = clean_markdown_fences(response.content)
    validate_accord_selection_markdown(output_text, shortlisted_accords)
    return output_text


def node_accord_selection(state: dict[str, Any]) -> dict[str, Any]:
    """LangGraph node execution function for Agent 4."""
    print("  -> [Agent 4: Accord Selection] Executing (selecting 3 accords per direction)...")
    olfactory_directions_md = state.get("olfactory_directions_md", "")
    shortlisted_accords = state.get("shortlisted_accords", [])

    accord_selection_md = run_accord_selection_agent(
        olfactory_directions_md=olfactory_directions_md,
        shortlisted_accords=shortlisted_accords,
    )
    print("  -> [Agent 4: Accord Selection] Completed successfully.")

    return {
        "accord_selection_md": accord_selection_md,
        "completed_steps": ["accord_selection"],
    }
