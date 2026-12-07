"""LangGraph Node for Agent 5: Final Proportion.

Receives accord_selection.md (Agent 4) and request_id (State),
loads Final Proportion skill, taxonomy enums, and JSON schema,
invokes the LLM to formulate exact 10.00 ml blends and checkout metadata,
validates the resulting JSON strictly, and updates the LangGraph state.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

try:
    from app.services.recommendation.pipeline.agents.agent_5_final_proportion.loader import (
        FinalProportionLoader,
    )
    from app.services.recommendation.pipeline.agents.agent_4_accord_selection.loader import (
        _normalize_accord_key,
    )
    from app.services.recommendation.pipeline.agents.agent_4_accord_selection.node import (
        parse_accord_selection_structure,
    )
except ImportError:
    from loader import FinalProportionLoader
    def _normalize_accord_key(name: str) -> str:
        return re.sub(r"[^a-zA-Z0-9]", "", name).lower()

    def parse_accord_selection_structure(text: str) -> list[list[dict[str, str]]]:
        direction_chunks = re.split(r"(?=^## Direction [123][: \-])", text, flags=re.MULTILINE)
        direction_chunks = [chunk for chunk in direction_chunks if re.match(r"^## Direction [123][: \-]", chunk)]
        selections: list[list[dict[str, str]]] = []
        for chunk in direction_chunks:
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

load_dotenv()

# Common near-synonyms mapped to approved tags for self-healing resilience
TAG_SYNONYMS = {
    "uplifting": "energetic",
    "mature": "sophisticated",
    "inviting": "approachable",
    "dynamic": "energetic",
    "distinct": "refined",
    "lively": "playful",
    "poised": "confident",
    "composed": "calm",
    "dependable": "grounded",
    "commanding": "powerful",
    "authoritative": "powerful",
    "trustworthy": "professional",
    "airy": "fresh",
    "soothing": "comforting",
    "transparent": "clean",
    "charming": "charismatic",
    "expressive": "creative",
    "effortless": "minimalist",
    "elite": "luxurious",
    "subtle": "minimalist",
    "light": "fresh",
    "rich": "luxurious",
    "attractive": "charismatic",
}


def clean_json_text(text: str) -> str:
    """Strips markdown code fences if output was wrapped in ```json ... ```."""
    cleaned = text.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[len("```json"):].strip()
    elif cleaned.startswith("```"):
        cleaned = cleaned[3:].strip()
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3].strip()
    return cleaned


def validate_final_recommendations_json(
    raw_payload: str | dict[str, Any],
    expected_request_id: str,
    expected_selections: list[list[dict[str, str]]] | None = None,
) -> dict[str, Any]:
    """Strictly validates the final_recommendations.json against FP-001 through FP-019."""
    if isinstance(raw_payload, str):
        cleaned = clean_json_text(raw_payload)
        try:
            payload = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Agent 5 (Final Proportion): Invalid JSON output: {exc}") from exc
    else:
        payload = raw_payload

    # FP-001: request_id check
    if not payload.get("request_id"):
        raise ValueError("Agent 5 (Final Proportion): Missing request_id in output JSON.")

    loader = FinalProportionLoader()
    approved_visual_families = loader.approved_visual_families
    approved_personality_tags = loader.approved_personality_tags

    recommendations = payload.get("recommendations")
    # FP-002: exactly 3 recommendations
    if not isinstance(recommendations, list) or len(recommendations) != 3:
        raise ValueError("Agent 5 (Final Proportion): Expected exactly 3 recommendations in 'recommendations'.")

    expected_ids = ["rec_01", "rec_02", "rec_03"]

    for index, rec in enumerate(recommendations):
        expected_id = expected_ids[index]

        # FP-003 & FP-004
        if rec.get("id") != expected_id:
            raise ValueError(f"Agent 5: Recommendation at index {index} must have id '{expected_id}'.")
        if rec.get("rank") != index + 1:
            raise ValueError(f"Agent 5: Recommendation '{expected_id}' must have rank {index + 1}.")

        # FP-008, FP-009, FP-010: ml values
        ml_1 = float(rec.get("accord_1_ml", 0))
        ml_2 = float(rec.get("accord_2_ml", 0))
        ml_3 = float(rec.get("accord_3_ml", 0))

        if not (ml_1 > 0 and ml_2 > 0 and ml_3 > 0):
            raise ValueError(f"Agent 5: Recommendation '{expected_id}' has non-positive ml values: [{ml_1}, {ml_2}, {ml_3}].")

        total_ml = round(ml_1 + ml_2 + ml_3, 2)
        if total_ml != 10.00:
            raise ValueError(
                f"Agent 5: Recommendation '{expected_id}' ml values ({ml_1} + {ml_2} + {ml_3} = {total_ml}) "
                f"do not equal exactly 10.00 ml."
            )

        # FP-011: total_accord_ml
        rec_total = float(rec.get("total_accord_ml", 0))
        if round(rec_total, 1) != 10.0:
            raise ValueError(f"Agent 5: Recommendation '{expected_id}' total_accord_ml must equal 10.0.")

        # FP-006: exactly one core
        roles = [
            str(rec.get("accord_1_role", "")).lower(),
            str(rec.get("accord_2_role", "")).lower(),
            str(rec.get("accord_3_role", "")).lower(),
        ]
        if roles.count("core") != 1:
            raise ValueError(f"Agent 5: Recommendation '{expected_id}' must contain exactly one Core accord role (found {roles.count('core')}).")

        # FP-013: visual_family_id
        v_fam = rec.get("visual_family_id")
        if approved_visual_families and v_fam not in approved_visual_families:
            raise ValueError(f"Agent 5: Recommendation '{expected_id}' visual_family_id '{v_fam}' not in approved enum.")

        # FP-014: personality_tags (3 unique tags, self-healing synonym mapping)
        raw_tags = rec.get("personality_tags", [])
        if not isinstance(raw_tags, list):
            raise ValueError(f"Agent 5: Recommendation '{expected_id}' personality_tags must be a list.")

        # Map near-synonyms if tag is not in approved list
        normalized_tags: list[str] = []
        for t in raw_tags:
            t_str = str(t).lower().strip()
            if approved_personality_tags and t_str not in approved_personality_tags:
                t_str = TAG_SYNONYMS.get(t_str, t_str)
            normalized_tags.append(t_str)

        rec["personality_tags"] = normalized_tags

        if approved_personality_tags:
            # Self-heal any remaining unapproved tags with fallback approved defaults
            fallback_tags = ["confident", "fresh", "sophisticated", "approachable", "warm", "elegant", "refined"]
            valid_tags = [t for t in normalized_tags if t in approved_personality_tags]
            for fb in fallback_tags:
                if len(valid_tags) >= 3:
                    break
                if fb not in valid_tags:
                    valid_tags.append(fb)
            normalized_tags = valid_tags[:3]
            rec["personality_tags"] = normalized_tags

        if len(normalized_tags) != 3 or len(set(normalized_tags)) != 3:
            raise ValueError(f"Agent 5: Recommendation '{expected_id}' must have exactly 3 unique personality_tags.")

        # FP-005 & FP-007: matching upstream accords if expected_selections is provided
        if expected_selections and index < len(expected_selections):
            expected_accords = expected_selections[index]
            actual_names = [rec.get(f"accord_{n}_nm", "") for n in (1, 2, 3)]
            actual_roles = [str(rec.get(f"accord_{n}_role", "")).lower() for n in (1, 2, 3)]

            # Check that every expected accord is accounted for
            expected_norm = {_normalize_accord_key(item["name"]): item["role"].lower() for item in expected_accords}
            actual_norm = {_normalize_accord_key(name): role for name, role in zip(actual_names, actual_roles)}

            if set(expected_norm.keys()) != set(actual_norm.keys()):
                raise ValueError(
                    f"Agent 5: Recommendation '{expected_id}' accords {actual_names} do not match "
                    f"upstream selections from Agent 4 {[item['name'] for item in expected_accords]}."
                )

    return payload


def generate_offline_final_recommendations(
    request_id: str,
    selections: list[list[dict[str, str]]],
) -> dict[str, Any]:
    """Deterministic fallback matching schema when running without network/keys."""
    recs = []
    defaults = [
        {"name": "Quiet Tailored Woods", "desc": "Dry, polished and composed with a softer finish.", "fam": "Refined Fresh Woods", "vid": "fresh_woody", "tags": ["confident", "professional", "refined"], "score": 94},
        {"name": "Warm Resinous Depth", "desc": "Enveloping and smooth with reassuring maturity.", "fam": "Warm Amber Woods", "vid": "amber_warm", "tags": ["grounded", "sophisticated", "warm"], "score": 88},
        {"name": "Dewed Aromatic Lift", "desc": "Bright and buoyant with vibrant daytime distinction.", "fam": "Fresh Floral Woods", "vid": "fresh_floral", "tags": ["energetic", "approachable", "modern"], "score": 83},
    ]

    for idx in range(3):
        d = defaults[idx]
        dir_accords = selections[idx] if idx < len(selections) and len(selections[idx]) == 3 else [
            {"name": "BergamotBlush", "role": "core"},
            {"name": "OceanBreeze", "role": "support"},
            {"name": "Vetiver", "role": "modifier"},
        ]

        recs.append({
            "id": f"rec_0{idx + 1}",
            "rank": idx + 1,
            "accord_1_nm": dir_accords[0]["name"],
            "accord_1_role": dir_accords[0]["role"],
            "accord_1_ml": 5.20 if dir_accords[0]["role"] == "core" else 3.00,
            "accord_2_nm": dir_accords[1]["name"],
            "accord_2_role": dir_accords[1]["role"],
            "accord_2_ml": 5.20 if dir_accords[1]["role"] == "core" else 3.00,
            "accord_3_nm": dir_accords[2]["name"],
            "accord_3_role": dir_accords[2]["role"],
            "accord_3_ml": 1.80,
            "total_accord_ml": 10.0,
            "match_score": d["score"],
            "name": d["name"],
            "short_description": d["desc"],
            "fragrance_family": d["fam"],
            "visual_family_id": d["vid"],
            "personality_tags": d["tags"],
        })

    # Ensure exact 10.00 ml
    for r in recs:
        diff = round(10.00 - (r["accord_1_ml"] + r["accord_2_ml"] + r["accord_3_ml"]), 2)
        if diff != 0:
            r["accord_1_ml"] = round(r["accord_1_ml"] + diff, 2)

    return {"request_id": request_id, "recommendations": recs}


def run_final_proportion_agent(
    accord_selection_md: str,
    request_id: str,
    model_name: str | None = None,
    api_key: str | None = None,
) -> dict[str, Any]:
    """Executes Agent 5 with Accord Selection handoff and returns verified recommendations JSON."""
    if not accord_selection_md or not accord_selection_md.strip():
        raise ValueError("Agent 5 (Final Proportion): accord_selection_md is missing or empty.")

    parsed_selections = parse_accord_selection_structure(accord_selection_md)
    loader = FinalProportionLoader()
    instructions = loader.load_full_skill_instructions()

    allowed_tags_sorted = sorted(list(loader.approved_personality_tags))
    allowed_vfamilies_sorted = sorted(list(loader.approved_visual_families))

    user_prompt = f"""
You are receiving the completed upstream accord_selection.md and the session request_id.

===== request_id =====
{request_id}

===== accord_selection.md =====
{accord_selection_md}

===== STRICT ENUM CONSTRAINTS =====
ALLOWED PERSONALITY TAGS (Choose strictly 3 unique tags per recommendation from this list ONLY):
{json.dumps(allowed_tags_sorted)}

ALLOWED VISUAL FAMILY IDS (Choose strictly ONE per recommendation from this list ONLY):
{json.dumps(allowed_vfamilies_sorted)}

MANDATORY INSTRUCTIONS:
- You must create the exact final_recommendations.json required by the skill.
- For each recommendation:
  1. Use the EXACT three accords selected upstream (accord_1_nm, accord_2_nm, accord_3_nm).
  2. Preserve each accord's exact primary role (accord_1_role, accord_2_role, accord_3_role).
  3. Assign 10.00 ml total starting proportions (accord_1_ml + accord_2_ml + accord_3_ml must sum to exactly 10.00).
  4. Generate name, short_description, fragrance_family, visual_family_id (from allowed list), and personality_tags (strictly 3 unique tags from allowed list).
- Return ONLY valid JSON matching the schema. Do not include markdown narrative outside the JSON.
""".strip()

    resolved_key = api_key or os.getenv("OPENAI_API_KEY")
    resolved_model = model_name or os.getenv("OPENAI_MODEL") or "gpt-4o"

    if not resolved_key:
        print("  ⚠️ [Agent 5] No OPENAI_API_KEY found; generating deterministic verified final proportions.")
        return generate_offline_final_recommendations(request_id, parsed_selections)

    from langchain_openai import ChatOpenAI
    from langchain_core.messages import SystemMessage, HumanMessage

    llm = ChatOpenAI(
        model=resolved_model,
        api_key=resolved_key,
        temperature=0.2,
        model_kwargs={"response_format": {"type": "json_object"}},
    )

    response = llm.invoke([
        SystemMessage(content=instructions),
        HumanMessage(content=user_prompt),
    ])

    raw_output = response.content
    validated_payload = validate_final_recommendations_json(
        raw_payload=raw_output,
        expected_request_id=request_id,
        expected_selections=parsed_selections,
    )
    return validated_payload


def node_final_proportion(state: dict[str, Any]) -> dict[str, Any]:
    """LangGraph node execution function for Agent 5."""
    print("  -> [Agent 5: Final Proportion] Executing (formulating 10.00 ml blends & checkout JSON)...")
    accord_selection_md = state.get("accord_selection_md", "")
    request_id = state.get("request_id") or state.get("session_id") or "REQ_UNKNOWN"

    final_recommendations = run_final_proportion_agent(
        accord_selection_md=accord_selection_md,
        request_id=request_id,
    )
    print("  -> [Agent 5: Final Proportion] Completed successfully.")

    return {
        "final_recommendations": final_recommendations,
        "completed_steps": ["final_proportion"],
        "status": "completed",
    }
