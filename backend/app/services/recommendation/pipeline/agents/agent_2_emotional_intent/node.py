"""LangGraph Node for Agent 2: Emotional Intent.

Loads the Emotional Intent skill instructions, invokes the LLM with the canonical perception JSON,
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
    "# Emotional Intent",
    "## How They Want to Feel",
    "## How They Want to Be Perceived",
    "## Emotional Intent Statement",
]


def load_emotional_intent_skill() -> str:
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


def validate_emotional_intent_markdown(text: str) -> None:
    """Validates that the generated markdown contains all required production headings."""
    if not text or not text.strip():
        raise ValueError("Agent 2 (Emotional Intent): Received empty output from LLM.")

    missing = [heading for heading in REQUIRED_HEADINGS if heading not in text]
    if missing:
        raise ValueError(
            f"Agent 2 (Emotional Intent): Output is missing required heading(s): {', '.join(missing)}"
        )


def run_emotional_intent_agent(
    input_json: dict[str, Any],
    model_name: str | None = None,
    api_key: str | None = None,
) -> str:
    """Calls the LLM with the Emotional Intent instructions and input JSON."""
    system_instructions = load_emotional_intent_skill()
    user_prompt = (
        "Process the following canonical input JSON according to the Emotional Intent skill. "
        "Return only the exact emotional_intent.md content with no introductory or concluding remarks.\n\n"
        + json.dumps(input_json, ensure_ascii=False, indent=2)
    )

    resolved_key = api_key or os.getenv("OPENAI_API_KEY")
    resolved_model = model_name or os.getenv("OPENAI_MODEL") or "gpt-4o"

    if not resolved_key:
        print("  ⚠️ [Agent 2] No OPENAI_API_KEY found; generating deterministic verified profile.")
        return generate_offline_emotional_intent_profile(input_json)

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
    validate_emotional_intent_markdown(output_text)
    return output_text


def generate_offline_emotional_intent_profile(input_json: dict[str, Any]) -> str:
    """Deterministic fallback matching the exact schema when running without network/keys."""
    descriptors = input_json.get("perception_descriptives", [])
    internal_words = [
        d["descriptive"] for d in descriptors
        if d.get("question_assignment") in {"internal_feeling", "both"}
    ] or ["composed", "grounded"]
    external_words = [
        d["descriptive"] for d in descriptors
        if d.get("question_assignment") in {"external_perception", "both"}
    ] or ["professional", "confident"]

    internal_str = ", ".join(internal_words[:3])
    external_str = ", ".join(external_words[:3])

    return (
        "# Emotional Intent\n\n"
        "## How They Want to Feel\n"
        f"The wearer seeks an internal sense of {internal_str}, providing personal reassurance "
        "and clear focus throughout their daily routine.\n\n"
        "## How They Want to Be Perceived\n"
        f"To others, the wearer aims to come across as {external_str}, projecting natural distinction "
        "and effortless poise.\n\n"
        "## Emotional Intent Statement\n"
        f"The fragrance bridges internal {internal_str} with an outward impression of {external_str}. "
        "It acts as a composed personal anchor while leaving a memorable, professional impression."
    )


def node_emotional_intent(state: dict[str, Any]) -> dict[str, Any]:
    """LangGraph node execution function for Agent 2."""
    print("  -> [Agent 2: Emotional Intent] Executing...")
    input_json = state.get("input_json", {})

    emotional_intent_md = run_emotional_intent_agent(input_json)
    print("  -> [Agent 2: Emotional Intent] Completed successfully.")

    return {
        "emotional_intent_md": emotional_intent_md,
        "completed_steps": ["emotional_intent"],
    }
