"""End-to-end integration test for the 5-Agent LangGraph Recommendation Pipeline.

Tests:
1. Climate parsing & canonical state extraction from database tables.
2. Full persistence of 5-agent audit trace, recommendations, and pre-cart items.
3. Default cart item auto-selection (100ml, qty 1) & activity trace logging.
4. Downstream cart retrieval (/cart) with image URLs, match scores, personality tags, and accord formula.
"""

from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path

# Add backend directory to sys.path
BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.constants.accords import AccordKey, ACCORD_DISPLAY_NAMES, ACCORD_NOTE_TYPES
from app.models.base import Base
from app.models.cart import CartActivityTrace, CartItem, PreCartItem
from app.models.recommendation import FinalUserRecommendation
from app.models.accord_scoring import MasterAccordTable
from app.models.quiz import (
    ClimateScoreTable,
    OccasionTable,
    PerceptionScoreTable,
    PersonalityScoreTable,
    SensitivityFilter,
)
from app.models.pricing import PriceConfig
from app.models.user import User
from app.models.session import UserSession
from app.services.cart import get_cart_data, resolve_perfume_image_url
from app.services.recommendation.pipeline.orchestrator import (
    extract_shortlisted_accords,
    parse_climate_code,
    prepare_canonical_state,
)
from app.services.recommendation.pipeline.persistence import persist_recommendation_state


def build_test_db():
    """Sets up an in-memory SQLite database seeded with master data."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    # Seed PriceConfig
    session.add(PriceConfig(size="50ml", price=1999.0))
    session.add(PriceConfig(size="100ml", price=2999.0))

    # Seed 24 Master Accords
    for key in AccordKey:
        session.add(
            MasterAccordTable(
                key=key.value,
                name=ACCORD_DISPLAY_NAMES.get(key),
                note_type=ACCORD_NOTE_TYPES.get(key),
            )
        )

    session.commit()
    return session


def test_climate_parsing():
    print("\n--- 1. Testing Climate Parsing ---")
    hhl = parse_climate_code("HHL")
    assert hhl == {"temperature": "warm", "humidity": "humid", "rain": "low"}
    cly = parse_climate_code("CLY")
    assert cly == {"temperature": "cold", "humidity": "dry", "rain": "high"}
    mmn = parse_climate_code("MMN")
    assert mmn == {"temperature": "mild", "humidity": "moderate", "rain": "low"}
    print("✓ parse_climate_code verified for all buckets")


def test_prepare_canonical_state(db):
    print("\n--- 2. Testing Canonical State Preparation from DB ---")
    user_id = uuid.uuid4()
    session_id = uuid.uuid4()

    # Insert test user and session
    db.add(User(id=user_id, phone_number="+919876543210", is_verified=True))
    db.add(UserSession(id=session_id, user_id=user_id, pincode="560001"))

    # Insert quiz answers
    db.add(PersonalityScoreTable(session_id=session_id, pr_1=80, pr_2=70, pr_3=30, pr_4=50, pr_5=40))
    db.add(PerceptionScoreTable(session_id=session_id, p_1=True, p_3=True))  # Professional, Confident
    db.add(OccasionTable(session_id=session_id, oc_2=True))  # office_work
    db.add(SensitivityFilter(session_id=session_id, has_skin_sensitivity=True, has_migraine_issues=False))
    db.add(ClimateScoreTable(session_id=session_id, climate_code="HHL"))
    db.commit()

    # Mock accord scores from Step 2
    mock_accord_scores = {
        "a4": {"combined_score": 0.85, "f_out_any": 0, "bring_back_flag": 0},  # Bergamot Blush
        "a14": {"combined_score": 0.82, "f_out_any": 0, "bring_back_flag": 0}, # Vetiver
        "a17": {"combined_score": 0.79, "f_out_any": 0, "bring_back_flag": 0}, # Spiced Woods
        "a12": {"combined_score": 0.76, "f_out_any": 0, "bring_back_flag": 0}, # Floral Mirage
        "a1": {"combined_score": 0.73, "f_out_any": 0, "bring_back_flag": 0},  # Ocean Breeze
        "a18": {"combined_score": 0.71, "f_out_any": 0, "bring_back_flag": 0}, # Amber Patchouli
        "a6": {"combined_score": 0.68, "f_out_any": 0, "bring_back_flag": 0},  # Rose and Dew
        "a20": {"combined_score": 0.65, "f_out_any": 0, "bring_back_flag": 0}, # Vanilla Dream
    }

    initial_state = prepare_canonical_state(
        db=db,
        session_id=session_id,
        accord_scores=mock_accord_scores,
    )

    assert initial_state["session_id"] == str(session_id)
    assert len(initial_state["shortlisted_accords"]) == 8
    assert "Bergamot Blush" in initial_state["shortlisted_accords"]
    assert "Vetiver" in initial_state["shortlisted_accords"]

    input_json = initial_state["input_json"]
    assert len(input_json["personality"]) == 5
    assert len(input_json["perception_descriptives"]) == 2
    assert any(o["occasion"] == "office_work" for o in input_json["occasions"])
    assert input_json["climate"]["temperature"] == "warm"
    assert input_json["sensitivities"]["skin_sensitivity"]["value"] is True
    print("✓ prepare_canonical_state accurately mapped all user traits, climate, and shortlist")

    return user_id, session_id


def test_persistence_and_cart_integration(db, user_id, session_id):
    print("\n--- 3. Testing Full Database Persistence & Checkout Flow ---")

    # Mock 5-Agent pipeline completion state
    mock_final_state = {
        "status": "completed",
        "completed_steps": ["target_user", "emotional_intent", "olfactory_direction", "accord_selection", "final_proportion"],
        "target_user_md": "# Target User Profile\n\n## Wearer Description\nPolished professional...",
        "emotional_intent_md": "# Emotional Intent\n\n## Objectives\nExude clarity and poise...",
        "olfactory_directions_md": "# Olfactory Directions\n\n## Direction 1: Crisp Vetiver...",
        "accord_selection_md": "# Accord Selection\n\n## Direction 1: Bergamot Blush + Vetiver + Spiced Woods...",
        "final_recommendations": {
            "request_id": str(session_id),
            "recommendations": [
                {
                    "id": "rec_01",
                    "rank": 1,
                    "name": "Architectural Vetiver",
                    "short_description": "A refined, luminous citrus and crisp earthy woody profile.",
                    "fragrance_family": "woody_aromatic",
                    "visual_family_id": "fresh_citrus",
                    "match_score": 93,
                    "personality_tags": ["professional", "refined", "confident"],
                    "accord_1_nm": "Bergamot Blush",
                    "accord_1_role": "support",
                    "accord_1_ml": 3.5,
                    "accord_2_nm": "Vetiver",
                    "accord_2_role": "core",
                    "accord_2_ml": 4.5,
                    "accord_3_nm": "Spiced Woods",
                    "accord_3_role": "modifier",
                    "accord_3_ml": 2.0,
                    "total_accord_ml": 10.0,
                },
                {
                    "id": "rec_02",
                    "rank": 2,
                    "name": "Amber Nocturne",
                    "short_description": "A deep and structured woody amber blend with gentle radiance.",
                    "fragrance_family": "oriental_woody",
                    "visual_family_id": "warm_spicy",
                    "match_score": 88,
                    "personality_tags": ["sophisticated", "grounded", "calm"],
                    "accord_1_nm": "Vetiver",
                    "accord_1_role": "core",
                    "accord_1_ml": 4.0,
                    "accord_2_nm": "Amber Patchouli",
                    "accord_2_role": "support",
                    "accord_2_ml": 3.5,
                    "accord_3_nm": "Spiced Woods",
                    "accord_3_role": "contrast",
                    "accord_3_ml": 2.5,
                    "total_accord_ml": 10.0,
                },
                {
                    "id": "rec_03",
                    "rank": 3,
                    "name": "Oceanic Dew",
                    "short_description": "An open and uplifting aquatic floral structure.",
                    "fragrance_family": "fresh_aquatic",
                    "visual_family_id": "oceanic_fresh",
                    "match_score": 83,
                    "personality_tags": ["energetic", "approachable", "clean"],
                    "accord_1_nm": "Ocean Breeze",
                    "accord_1_role": "core",
                    "accord_1_ml": 5.0,
                    "accord_2_nm": "Floral Mirage",
                    "accord_2_role": "support",
                    "accord_2_ml": 3.0,
                    "accord_3_nm": "Bergamot Blush",
                    "accord_3_role": "modifier",
                    "accord_3_ml": 2.0,
                    "total_accord_ml": 10.0,
                },
            ],
        },
    }

    # Persist the state
    persist_res = persist_recommendation_state(
        db=db,
        session_id=session_id,
        user_id=user_id,
        state=mock_final_state,
    )

    assert persist_res["pre_cart_items_count"] == 3

    # 1. Verify final_user_recommendation
    rec_record = db.query(FinalUserRecommendation).filter(FinalUserRecommendation.session_id == session_id).first()
    assert rec_record is not None
    assert rec_record.pipeline_version == "v3_langgraph"
    assert rec_record.user_id == user_id
    assert "target_user_md" in rec_record.audit_trace
    assert "emotional_intent_md" in rec_record.audit_trace
    assert "olfactory_directions_md" in rec_record.audit_trace
    assert "accord_selection_md" in rec_record.audit_trace
    print("✓ FinalUserRecommendation stored with complete 5-agent audit trace and user_id foreign key")

    # 2. Verify pre_cart_items
    pre_items = db.query(PreCartItem).filter(PreCartItem.session_id == session_id).order_by(PreCartItem.recommendation_rank).all()
    assert len(pre_items) == 3
    assert pre_items[0].recommendation_rank == 1
    assert pre_items[0].is_default_selected is True
    assert pre_items[0].visual_family_id == "fresh_citrus"
    assert pre_items[0].image_url == "/static/perfumes/fresh_citrus.png"
    assert pre_items[0].match_score == 93
    assert pre_items[0].personality_tags == ["professional", "refined", "confident"]
    assert pre_items[0].accord_1_role == "support"
    assert float(pre_items[0].accord_1_volume_ml) == 3.5

    assert pre_items[1].is_default_selected is False
    assert pre_items[1].match_score == 88
    assert pre_items[1].visual_family_id == "warm_spicy"
    print("✓ PreCartItem records created with visual_family_id, image_url, match_score, personality_tags, and accord roles")

    # 3. Verify cart_items & cart_activity_traces
    cart_items = db.query(CartItem).all()
    assert len(cart_items) == 1
    assert cart_items[0].pre_cart_item_id == pre_items[0].id
    assert cart_items[0].size == "100ml"
    assert cart_items[0].qty == 1

    traces = db.query(CartActivityTrace).all()
    assert len(traces) == 1
    assert traces[0].action_type == "add_card"
    assert traces[0].combo_name == "Architectural Vetiver"
    assert traces[0].size == "100ml"
    print("✓ Rank 1 auto-selected in CartItem (100ml, qty 1) and logged in CartActivityTrace")

    # 4. Verify get_cart_data downstream response
    cart_data = get_cart_data(db=db, session_id=session_id, user_id=user_id)
    assert cart_data["success"] is True
    assert len(cart_data["combinations"]) == 3

    comb_1 = cart_data["combinations"][0]
    assert comb_1["combo_name"] == "Architectural Vetiver"
    assert comb_1["visual_family_id"] == "fresh_citrus"
    assert comb_1["image_url"] == "/static/perfumes/fresh_citrus.png"
    assert comb_1["match_score"] == 93
    assert comb_1["personality_tags"] == ["professional", "refined", "confident"]
    assert len(comb_1["selections"]) == 1
    assert comb_1["selections"][0]["size"] == "100ml"
    assert comb_1["selections"][0]["qty"] == 1
    assert len(comb_1["formula"]) == 3
    assert comb_1["formula"][0]["accord_name"] == "Bergamot Blush"
    print("✓ get_cart_data returned complete payload matching PDF UI spec for checkout screen")


def main():
    print("=" * 70)
    print("🧪 Running End-to-End Recommendation & Cart Integration Test")
    print("=" * 70)

    db = build_test_db()
    test_climate_parsing()
    user_id, session_id = test_prepare_canonical_state(db)
    test_persistence_and_cart_integration(db, user_id, session_id)

    print("\n" + "=" * 70)
    print("🎉 ALL INTEGRATION TESTS PASSED 100% SUCCESSFULLY!")
    print("=" * 70)


if __name__ == "__main__":
    main()
