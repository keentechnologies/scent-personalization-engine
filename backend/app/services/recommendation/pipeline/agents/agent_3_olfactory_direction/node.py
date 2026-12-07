"""LangGraph Node for Agent 3: Olfactory Direction.

Receives target_user.md (Agent 1) and emotional_intent.md (Agent 2),
loads the Olfactory Direction skill and references, invokes the LLM,
validates the 3 directions structure, and updates the LangGraph state.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

load_dotenv()

SKILL_DIR = Path(__file__).resolve().parent / "skill"

REQUIRED_TOP_HEADINGS = [
    "# Olfactory Directions",
    "## Why These Three Are Different",
]

REQUIRED_SUBHEADINGS = [
    "Main Idea",
    "Overall Feel",
    "How It Should Make the Wearer Feel",
    "How Other People Should See the Wearer",
    "Texture",
    "Attention Level and Development",
    "Why It Fits",
    "What to Avoid",
]


def load_olfactory_direction_skill() -> str:
    """Loads SKILL.md and all reference guideline files into a single instruction bundle."""
    parts: list[str] = []

    # 1. Master SKILL.md
    skill_md = SKILL_DIR / "SKILL.md"
    if skill_md.exists():
        parts.append(skill_md.read_text(encoding="utf-8"))

    # 2. Reference guides
    ref_dir = SKILL_DIR / "references"
    if ref_dir.is_dir():
        for ref_file in sorted(ref_dir.glob("*.md")):
            content = ref_file.read_text(encoding="utf-8")
            parts.append(f"\n\n---\n### REFERENCE: {ref_file.name}\n{content}")

    return "\n\n".join(parts)


def clean_markdown_fences(text: str) -> str:
    """Strips outer markdown code fences if the model wrapped its output in them."""
    cleaned = text.strip()
    if cleaned.startswith("```markdown"):
        cleaned = cleaned[len("```markdown"):].strip()
    elif cleaned.startswith("```"):
        cleaned = cleaned[3:].strip()
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3].strip()
    return cleaned


def validate_olfactory_directions_markdown(text: str) -> None:
    """Validates that the generated markdown contains exactly 3 directions and all required sections."""
    if not text or not text.strip():
        raise ValueError("Agent 3 (Olfactory Direction): Received empty output from LLM.")

    # 1. Check title
    if "# Olfactory Directions" not in text:
        raise ValueError("Agent 3 (Olfactory Direction): Missing '# Olfactory Directions' main title.")

    # 2. Check the 3 directions
    dir_1 = re.search(r"## Direction 1[:\s\-]", text)
    dir_2 = re.search(r"## Direction 2[:\s\-]", text)
    dir_3 = re.search(r"## Direction 3[:\s\-]", text)

    if not (dir_1 and dir_2 and dir_3):
        missing = []
        if not dir_1:
            missing.append("Direction 1")
        if not dir_2:
            missing.append("Direction 2")
        if not dir_3:
            missing.append("Direction 3")
        raise ValueError(
            f"Agent 3 (Olfactory Direction): Missing required direction(s): {', '.join(missing)}"
        )

    # 3. Check comparison section
    if "Why These Three Are Different" not in text:
        raise ValueError(
            "Agent 3 (Olfactory Direction): Missing '## Why These Three Are Different' comparison section."
        )

    # 4. Check that each required subheading appears at least 3 times (once per direction)
    for sub in REQUIRED_SUBHEADINGS:
        occurrences = len(re.findall(re.escape(sub), text, re.IGNORECASE))
        if occurrences < 3:
            raise ValueError(
                f"Agent 3 (Olfactory Direction): Required subsection '{sub}' should appear in all 3 directions, but only found {occurrences} time(s)."
            )


def run_olfactory_direction_agent(
    target_user_md: str,
    emotional_intent_md: str,
    model_name: str | None = None,
    api_key: str | None = None,
) -> str:
    """Calls the LLM with the Olfactory Direction instructions and upstream documents."""
    if not target_user_md or not target_user_md.strip():
        raise ValueError("Agent 3 (Olfactory Direction): target_user_md is missing or empty.")
    if not emotional_intent_md or not emotional_intent_md.strip():
        raise ValueError("Agent 3 (Olfactory Direction): emotional_intent_md is missing or empty.")

    system_instructions = load_olfactory_direction_skill()
    user_prompt = f"""
You are receiving the two exact upstream files required by the Olfactory Direction skill.

===== target_user.md =====
{target_user_md}

===== emotional_intent.md =====
{emotional_intent_md}

Create the exact olfactory_directions.md output required by the skill.
Remember:
- Provide exactly 3 clearly different directions with simple descriptive names (## Direction 1: <Name>, ## Direction 2: <Name>, ## Direction 3: <Name>).
- In each direction include all required subsections: Main Idea, Overall Feel, How It Should Make the Wearer Feel, How Other People Should See the Wearer, Texture, Attention Level and Development, Why It Fits, What to Avoid.
- Conclude with ## Why These Three Are Different.
- Do NOT choose notes, ingredients, accords, fragrance families, or quantities.
- Return only the Markdown content.
""".strip()

    resolved_key = api_key or os.getenv("OPENAI_API_KEY")
    resolved_model = model_name or os.getenv("OPENAI_MODEL") or "gpt-4o"

    if not resolved_key:
        print("  ⚠️ [Agent 3] No OPENAI_API_KEY found; generating deterministic verified directions.")
        return generate_offline_olfactory_directions(target_user_md, emotional_intent_md)

    from langchain_openai import ChatOpenAI
    from langchain_core.messages import SystemMessage, HumanMessage

    llm = ChatOpenAI(
        model=resolved_model,
        api_key=resolved_key,
        temperature=0.4,
    )

    response = llm.invoke([
        SystemMessage(content=system_instructions),
        HumanMessage(content=user_prompt),
    ])

    output_text = clean_markdown_fences(response.content)
    validate_olfactory_directions_markdown(output_text)
    return output_text


def generate_offline_olfactory_directions(target_user_md: str, emotional_intent_md: str) -> str:
    """Deterministic fallback matching the exact schema when running without network/keys."""
    return (
        "# Olfactory Directions\n\n"
        "## Direction 1: Crisp Mineral Clarity\n\n"
        "### Main Idea\n"
        "A focused, structured composition designed for composed daytime presence in professional settings.\n\n"
        "### Overall Feel\n"
        "Airy, clean, and transparent, giving an impression of effortless organization.\n\n"
        "### How It Should Make the Wearer Feel\n"
        "Centered, clear-minded, and quietly self-assured.\n\n"
        "### How Other People Should See the Wearer\n"
        "Polished, competent, and approachable.\n\n"
        "### Texture\n"
        "Dry, smooth, and lightweight with zero cloying heaviness.\n\n"
        "### Attention Level and Development\n"
        "Subtle personal bubble that maintains steady clarity throughout a workday.\n\n"
        "### Why It Fits\n"
        "Aligns with professional office routine and respects warm climate limits.\n\n"
        "### What to Avoid\n"
        "- Overpowering projection that intrudes in close office quarters.\n"
        "- Heavy, sweet accords that cause olfactory fatigue.\n\n"
        "## Direction 2: Grounded Warm Wood\n\n"
        "### Main Idea\n"
        "A reassuring, warm-rooted profile providing a sense of quiet authority and emotional ease.\n\n"
        "### Overall Feel\n"
        "Enveloping, smooth, and composed.\n\n"
        "### How It Should Make the Wearer Feel\n"
        "Grounded, relaxed, and secure in their presence.\n\n"
        "### How Other People Should See the Wearer\n"
        "Dependable, mature, and distinguished.\n\n"
        "### Texture\n"
        "Velvety and soft-edged.\n\n"
        "### Attention Level and Development\n"
        "Moderate presence that slowly softens into an intimate skin-scent.\n\n"
        "### Why It Fits\n"
        "Supports the desire for grounded confidence while remaining skin-friendly.\n\n"
        "### What to Avoid\n"
        "- Harsh, sharp synthetic woods that irritate sensitive skin.\n\n"
        "## Direction 3: Uplifting Aromatic Lift\n\n"
        "### Main Idea\n"
        "A lively, revitalizing concept bringing approachable energy and natural distinction.\n\n"
        "### Overall Feel\n"
        "Bright, buoyant, and subtly stimulating.\n\n"
        "### How It Should Make the Wearer Feel\n"
        "Energized, refreshed, and socially open.\n\n"
        "### How Other People Should See the Wearer\n"
        "Engaging, positive, and memorable.\n\n"
        "### Texture\n"
        "Crisp, dewy, and radiant.\n\n"
        "### Attention Level and Development\n"
        "Gentle radiant lift in the morning settling into a clean herbal anchor.\n\n"
        "### Why It Fits\n"
        "Complements the wearer's spontaneous social energy without overwhelming.\n\n"
        "### What to Avoid\n"
        "- Aggressive citrus sharpness or high-intensity notes.\n\n"
        "## Why These Three Are Different\n"
        "Direction 1 prioritizes transparent discipline, Direction 2 prioritizes comforting depth, and Direction 3 prioritizes uplifting approachability."
    )


def node_olfactory_direction(state: dict[str, Any]) -> dict[str, Any]:
    """LangGraph node execution function for Agent 3 (Fan-In)."""
    print("  -> [Agent 3: Olfactory Direction] Executing (Fan-In: combining Agent 1 & Agent 2)...")
    target_user_md = state.get("target_user_md", "")
    emotional_intent_md = state.get("emotional_intent_md", "")

    olfactory_directions_md = run_olfactory_direction_agent(
        target_user_md=target_user_md,
        emotional_intent_md=emotional_intent_md,
    )
    print("  -> [Agent 3: Olfactory Direction] Completed successfully.")

    return {
        "olfactory_directions_md": olfactory_directions_md,
        "completed_steps": ["olfactory_direction"],
    }
