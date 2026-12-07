from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.constants.quiz_flow import (
    CLIMATE_HUMIDITY_MAP,
    CLIMATE_RAIN_MAP,
    CLIMATE_TEMP_MAP,
    DEFAULT_CLIMATE_PROFILE,
    DEFAULT_OCCASION,
    DEFAULT_PERCEPTION_DESCRIPTORS,
    DEFAULT_PERSONALITY_SCORE,
    OCCASION_CANONICAL_MAP,
    PERCEPTION_DISPLAY_NAMES,
    PERSONALITY_CANONICAL_FIELDS,
    PerceptionKey,
    SENSITIVITY_CANONICAL_COLUMNS,
)
from app.models.accord_scoring import MasterAccordTable
from app.models.quiz import (
    ClimateScoreTable,
    OccasionTable,
    PerceptionScoreTable,
    PersonalityScoreTable,
    SensitivityFilter,
)
from app.services.recommendation.pipeline.agents.agent_1_target_user.mapper import Agent1Mapper
from app.services.recommendation.pipeline.agents.agent_2_emotional_intent.mapper import Agent2Mapper
from app.services.recommendation.pipeline.graph import recommendation_app
from app.services.recommendation.pipeline.persistence import persist_recommendation_state
from app.services.recommendation.pipeline.state import RecommendationState

logger = logging.getLogger(__name__)

SHORTLIST_CLEAN_THRESHOLD = 10
SHORTLIST_TOP_K = 8


def parse_climate_code(climate_code: str | None) -> dict[str, str]:
    """Converts 3-letter climate code (e.g. 'HHL', 'MMN') to canonical climate profile."""
    if not climate_code or len(climate_code) < 3:
        return dict(DEFAULT_CLIMATE_PROFILE)

    t_char, h_char, r_char = climate_code[0].upper(), climate_code[1].upper(), climate_code[2].upper()

    return {
        "temperature": CLIMATE_TEMP_MAP.get(t_char, DEFAULT_CLIMATE_PROFILE["temperature"]),
        "humidity": CLIMATE_HUMIDITY_MAP.get(h_char, DEFAULT_CLIMATE_PROFILE["humidity"]),
        "rain": CLIMATE_RAIN_MAP.get(r_char, DEFAULT_CLIMATE_PROFILE["rain"]),
    }


def extract_shortlisted_accords(db: Session, accord_scores: dict[str, Any]) -> list[str]:
    master_accords = db.query(MasterAccordTable).all()
    key_to_name = {acc.key: acc.name for acc in master_accords}

    # 1. Clean accords (f_out_any == 0)
    clean_keys = [k for k, v in accord_scores.items() if v.get("f_out_any", 0) == 0]

    # 2. Apply override rule if clean count < SHORTLIST_CLEAN_THRESHOLD
    if len(clean_keys) < SHORTLIST_CLEAN_THRESHOLD:
        eligible_keys = [
            k for k, v in accord_scores.items()
            if v.get("f_out_any", 0) == 0 or v.get("bring_back_flag", 0) == 1
        ]
    else:
        eligible_keys = clean_keys

    if not eligible_keys:
        eligible_keys = list(accord_scores.keys())

    # 3. Sort by combined_score descending
    sorted_keys = sorted(
        eligible_keys,
        key=lambda k: accord_scores[k].get("combined_score", 0.0),
        reverse=True,
    )

    # 4. Take top SHORTLIST_TOP_K accords
    shortlisted = [key_to_name.get(k, k) for k in sorted_keys[:SHORTLIST_TOP_K]]
    return shortlisted


def _get_climate_code(session_id: UUID, db: Session) -> str | None:
    climate_row = (
        db.query(ClimateScoreTable)
        .filter(ClimateScoreTable.session_id == session_id)
        .first()
    )
    if climate_row and getattr(climate_row, "climate_code", None):
        return climate_row.climate_code
    return None


def prepare_canonical_state(
    db: Session,
    session_id: UUID,
    accord_scores: dict[str, Any],
) -> RecommendationState:
    # 1. Personality scores (pr_1..pr_5)
    personality_row = (
        db.query(PersonalityScoreTable)
        .filter(PersonalityScoreTable.session_id == session_id)
        .first()
    )
    personality_scores = {
        canonical_key: float(getattr(personality_row, col_name, DEFAULT_PERSONALITY_SCORE) or DEFAULT_PERSONALITY_SCORE)
        for col_name, canonical_key in PERSONALITY_CANONICAL_FIELDS.items()
    }

    # 2. Perception descriptors (p_1..p_22)
    perception_row = (
        db.query(PerceptionScoreTable)
        .filter(PerceptionScoreTable.session_id == session_id)
        .first()
    )
    selected_descriptors = [
        PERCEPTION_DISPLAY_NAMES[key].lower()
        for idx, key in enumerate(PerceptionKey, start=1)
        if perception_row and getattr(perception_row, f"p_{idx}", False)
    ]
    if not selected_descriptors:
        selected_descriptors = list(DEFAULT_PERCEPTION_DESCRIPTORS)

    # 3. Occasions (oc_1..oc_44)
    occasion_row = (
        db.query(OccasionTable)
        .filter(OccasionTable.session_id == session_id)
        .first()
    )
    mapped_occasions: list[str] = []
    if occasion_row:
        for oc_key, oc_canonical in OCCASION_CANONICAL_MAP.items():
            if getattr(occasion_row, oc_key, False) and oc_canonical not in mapped_occasions:
                mapped_occasions.append(oc_canonical)
    if not mapped_occasions:
        mapped_occasions = [DEFAULT_OCCASION]

    # 4. Sensitivities
    sens_row = (
        db.query(SensitivityFilter)
        .filter(SensitivityFilter.session_id == session_id)
        .first()
    )
    sensitivities_dict = {
        canonical_key: bool(getattr(sens_row, col_name, False))
        for col_name, canonical_key in SENSITIVITY_CANONICAL_COLUMNS.items()
    }

    # 5. Climate
    climate_code = _get_climate_code(session_id, db)
    climate_dict = parse_climate_code(climate_code)

    # 6. Apply deterministic mappers for Agent 1 and Agent 2
    mapper_1 = Agent1Mapper()
    prepared_1 = mapper_1.prepare_input(
        request_id=str(session_id),
        personality_scores=personality_scores,
        occasions=mapped_occasions,
        climate=climate_dict,
        sensitivities=sensitivities_dict,
    )

    mapper_2 = Agent2Mapper()
    prepared_2 = mapper_2.prepare_input(
        request_id=str(session_id),
        selected_descriptives=selected_descriptors,
        personality_scores=personality_scores,
    )

    # 7. Merge into canonical input payload
    input_json: dict[str, Any] = {
        "request_id": str(session_id),
        "personality": prepared_1.get("personality", []),
        "perception_descriptives": prepared_2.get("perception_descriptives", []),
        "occasions": prepared_1.get("occasions", []),
        "climate": prepared_1.get("climate", {}),
        "sensitivity": prepared_1.get("sensitivity", {}),
        "sensitivities": prepared_1.get("sensitivity", {}),
    }

    # 8. Extract shortlisted accords
    shortlisted_accords = extract_shortlisted_accords(db, accord_scores)

    initial_state: RecommendationState = {
        "request_id": str(session_id),
        "session_id": str(session_id),
        "input_json": input_json,
        "shortlisted_accords": shortlisted_accords,
        "status": "initialized",
        "completed_steps": [],
        "errors": [],
    }

    return initial_state


def execute_recommendation_pipeline(
    db: Session,
    session_id: UUID,
    current_user: Any,
    accord_scores: dict[str, Any],
) -> dict[str, Any]:
    logger.info("Initializing LangGraph recommendation engine for session %s", session_id)

    # 1. Build initial state from DB
    initial_state = prepare_canonical_state(
        db=db,
        session_id=session_id,
        accord_scores=accord_scores,
    )

    # 2. Execute LangGraph recommendation graph
    logger.info("Invoking LangGraph pipeline with %d shortlisted accords...", len(initial_state["shortlisted_accords"]))
    final_state = recommendation_app.invoke(initial_state)

    if final_state.get("status") == "failed":
        err_msg = "; ".join(final_state.get("errors", ["Unknown pipeline failure"]))
        raise RuntimeError(f"LangGraph recommendation execution failed: {err_msg}")

    # 3. Persist recommendation record, complete 5-agent audit trace, and pre-cart items
    logger.info("Persisting recommendations, audit trail, and pre-cart items to database...")
    persist_recommendation_state(
        db=db,
        session_id=session_id,
        user_id=current_user.id,
        state=final_state,
    )

    logger.info("Recommendation pipeline successfully completed for session %s", session_id)
    return final_state.get("final_recommendations", {})
