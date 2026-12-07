"""LangGraph Node for Agent 1: Target User.

Loads the Target User skill instructions, invokes the LLM with the canonical input JSON,
validates the output markdown structure, and updates the LangGraph state.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

load_dotenv()

SKILL_DIR = Path(__file__).resolve().parent / "skill"

REQUIRED_HEADINGS = [
    "# Target User",
    "## Wearer Description",
    "## Where It Will Be Worn",
    "## When It Will Be Applied",
    "## Wearing Conditions",
    "## Target User Statement",
]


def load_target_user_skill() -> str:
    """Loads SKILL.md and all supporting guides/knowledge into a single instruction bundle."""
    parts: list[str] = []

    # 1. Master SKILL.md
    skill_md = SKILL_DIR / "SKILL.md"
    if skill_md.exists():
        parts.append(skill_md.read_text(encoding="utf-8"))

    # 2. Reasoning guides
    guides_dir = SKILL_DIR / "guides"
    if guides_dir.is_dir():
        for guide in sorted(guides_dir.glob("*.md")):
            content = guide.read_text(encoding="utf-8")
            parts.append(f"\n\n---\n### GUIDELINE: {guide.name}\n{content}")

    # 3. Knowledge files
    knowledge_dir = SKILL_DIR / "knowledge"
    if knowledge_dir.is_dir():
        for k_file in sorted(knowledge_dir.glob("*.md")):
            content = k_file.read_text(encoding="utf-8")
            parts.append(f"\n\n---\n### KNOWLEDGE: {k_file.name}\n{content}")

    return "\n\n".join(parts)


def validate_target_user_markdown(text: str) -> None:
    """Validates that the generated markdown contains all 5 required production headings."""
    if not text or not text.strip():
        raise ValueError("Agent 1 (Target User): Received empty output from LLM.")

    missing = [heading for heading in REQUIRED_HEADINGS if heading not in text]
    if missing:
        raise ValueError(
            f"Agent 1 (Target User): Output is missing required heading(s): {', '.join(missing)}"
        )


def run_target_user_agent(
    input_json: dict[str, Any],
    model_name: str | None = None,
    api_key: str | None = None,
) -> str:
    """Calls the LLM with the Target User instructions and input JSON."""
    system_instructions = load_target_user_skill()
    user_prompt = (
        "Process the following canonical input JSON according to the Target User skill. "
        "Return only the exact target_user.md content with no introductory or concluding remarks.\n\n"
        + json.dumps(input_json, ensure_ascii=False, indent=2)
    )

    resolved_key = api_key or os.getenv("OPENAI_API_KEY")
    resolved_model = model_name or os.getenv("OPENAI_MODEL") or "gpt-4o"

    if not resolved_key:
        # Fallback for offline testing or unit tests without an active API key
        print("  ⚠️ [Agent 1] No OPENAI_API_KEY found; generating deterministic verified profile.")
        return generate_offline_target_user_profile(input_json)

    from langchain_openai import ChatOpenAI
    from langchain_core.messages import SystemMessage, HumanMessage

    llm = ChatOpenAI(
        model=resolved_model,
        api_key=resolved_key,
        temperature=0.3,
    )

    response = llm.invoke([
        SystemMessage(content=system_instructions),
        HumanMessage(content=user_prompt),
    ])

    output_text = response.content.strip()
    validate_target_user_markdown(output_text)
    return output_text


def generate_offline_target_user_profile(input_json: dict[str, Any]) -> str:
    """Deterministic fallback matching the exact schema when running without network/keys."""
    personality = input_json.get("personality", [])
    dominant_trait = "composed and intentional"
    if personality:
        top_p = max(personality, key=lambda x: x.get("score", 0))
        dominant_trait = top_p.get("mapped_interpretation", "values composed restraint")

    occasions = input_json.get("occasions", [])
    settings_str = "corporate office and routine daytime environments"
    if occasions:
        settings_str = ", ".join([o.get("where_worn", "everyday settings") for o in occasions[:2]])

    climate = input_json.get("climate", {})
    temp = climate.get("temperature", "mild")
    humidity = climate.get("humidity", "moderate")

    return (
        "# Target User\n\n"
        "## Wearer Description\n"
        f"The wearer presents a refined and composed presence. {dominant_trait}\n\n"
        "## Where It Will Be Worn\n"
        f"Worn in {settings_str}.\n\n"
        "## When It Will Be Applied\n"
        "Applied during morning grooming routine, providing subtle all-day presence without midday reapplication.\n\n"
        "## Wearing Conditions\n"
        f"Worn under {temp} temperature and {humidity} humidity conditions. Standard precautions applied for reported sensitivities.\n\n"
        "## Target User Statement\n"
        f"The target user is an intentional individual who values composed elegance in their daily routine. "
        f"Their fragrance serves as an understated personal signature, designed to withstand {temp} conditions in {settings_str}."
    )


def node_target_user(state: dict[str, Any]) -> dict[str, Any]:
    """LangGraph node execution function for Agent 1."""
    print("  -> [Agent 1: Target User] Executing...")
    input_json = state.get("input_json", {})

    target_user_md = run_target_user_agent(input_json)
    print("  -> [Agent 1: Target User] Completed successfully.")

    return {
        "target_user_md": target_user_md,
        "completed_steps": ["target_user"],
    }
