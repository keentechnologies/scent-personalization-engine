"""Batch Runner for Quiz Responses against the 5-Agent Recommendation Pipeline.

Imports existing database models, seeders, accord scoring, canonical state
preparation, LangGraph recommendation pipeline, and cart formatting.
Processes each respondent row from the Google Form CSV, runs the complete
pipeline, and exports top 3 recommendations into CSV, JSON, and Markdown reports.
"""

from __future__ import annotations

import csv
import json
import logging
import os
import sys
import uuid
from pathlib import Path
from typing import Any

# Configure environment before importing app modules
BACKEND_DIR = Path(__file__).resolve().parents[2]
WORKSPACE_ROOT = BACKEND_DIR.parents[1]
ENV_FILE = BACKEND_DIR / ".env"
if not ENV_FILE.exists():
    ENV_FILE = BACKEND_DIR.parent / ".env"

if ENV_FILE.exists():
    from dotenv import load_dotenv
    load_dotenv(ENV_FILE)

# Ensure SQLite database for isolated batch testing
DB_PATH = Path(__file__).resolve().parent / "quiz_batch_test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{DB_PATH}"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy.orm import Session

from app.database import engine, SessionLocal
from app.models.base import Base
from app.models.user import User
from app.models.session import UserSession
from app.models.quiz import (
    ClimateScoreTable,
    GenderScoreTable,
    OccasionTable,
    PerceptionScoreTable,
    PersonalityScoreTable,
    SensitivityFilter,
)
from app.models.pricing import PriceConfig
from app.database.seeds.runner import run_all as seed_all_master_data
from app.services.accord_scoring import compute_and_store_all_accord_scores
from app.services.recommendation.pipeline.orchestrator import (
    prepare_canonical_state,
)
from app.services.recommendation.pipeline.graph import recommendation_app
from app.services.recommendation.pipeline.persistence import persist_recommendation_state
from app.services.cart import get_cart_data

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# Canonical Perception Mapping
PERCEPTION_MAP = {
    "professional": "p_1",
    "approachable": "p_2",
    "confident": "p_3",
    "commanding": "p_4",
    "effortless": "p_5",
    "refined": "p_6",
    "elite": "p_7",
    "grounded": "p_8",
    "dependable": "p_9",
    "mature": "p_10",
    "youthful": "p_11",
    "romantic": "p_12",
    "mysterious": "p_13",
    "bold": "p_14",
    "expressive": "p_15",
    "subtle": "p_16",
    "fresh": "p_17",
    "light": "p_18",
    "energizing": "p_19",
    "rich": "p_20",
    "attractive": "p_21",
    "warm": "p_22",
}

# Canonical Occasion Mapping
OCCASION_NAME_MAP = {
    "dailywear": "oc_1",
    "daily wear": "oc_1",
    "office/work": "oc_2",
    "office / work": "oc_2",
    "interview": "oc_4",
    "college/classes": "oc_5",
    "college / classes": "oc_5",
    "casual outing": "oc_6",
    "casual daytime outing": "oc_6",
    "gym/workout": "oc_9",
    "gym / workout": "oc_9",
    "outdooractivity/sports": "oc_11",
    "outdoor activity / sports": "oc_11",
    "travel/airport/longcommute": "oc_12",
    "travel / airport / long commute": "oc_12",
    "evening outing": "oc_17",
    "dinner": "oc_18",
    "finedining": "oc_19",
    "fine dining": "oc_19",
    "datenight": "oc_20",
    "date night": "oc_20",
    "party/socialnightout": "oc_22",
    "party / social night out": "oc_22",
    "weddingguest": "oc_24",
    "wedding guest": "oc_24",
    "festival/celebration": "oc_26",
    "festival / celebration": "oc_26",
    "religious/spiritualsetting": "oc_28",
    "religious / spiritual setting": "oc_28",
    "after shower / freshening up": "oc_37",
}


def parse_boolean(value: Any) -> bool:
    if not value:
        return False
    v = str(value).strip().lower()
    return v in ("yes", "true", "1", "y")


def parse_gender_score(value: Any) -> float:
    if not value:
        return 0.5
    v = str(value).strip().lower()
    if v == "yes":
        return 1.0
    if v == "no":
        return 0.0
    return 0.5  # "I Dont Mind" or fallback


def parse_personality_score(value: Any) -> int:
    try:
        val = float(str(value).strip())
        if val <= 10.0:
            return int(round(val * 10))
        return int(round(val))
    except (ValueError, TypeError):
        return 50


def init_database() -> None:
    """Initializes SQLite schema and seeds master data if needed."""
    logger.info("Initializing SQLite database at %s...", DB_PATH)
    Base.metadata.create_all(engine)
    session = SessionLocal()
    try:
        from app.models.accord_scoring import MasterAccordTable
        if session.query(MasterAccordTable).count() < 24:
            logger.info("Seeding master data into database...")
            seed_all_master_data(exit_on_finish=False)
            # Seed PriceConfig
            session.add(PriceConfig(size="50ml", price=1999.0))
            session.add(PriceConfig(size="100ml", price=2999.0))
            session.commit()
            logger.info("Master data successfully seeded.")
    finally:
        session.close()


def process_response_row(row: dict[str, str], db: Session) -> dict[str, Any]:
    """Processes a single CSV row and returns top 3 recommendations."""
    name = row.get("name", "").strip() or "Anonymous"
    timestamp = row.get("Timestamp", "").strip()
    logger.info("Processing respondent: %s (%s)", name, timestamp)

    user_id = uuid.uuid4()
    session_id = uuid.uuid4()

    # 1. Create User and Session
    user = User(
        id=user_id,
        phone_number=f"+91{str(uuid.uuid4().int)[:10]}",
        is_verified=True,
    )
    db.add(user)

    user_session = UserSession(
        id=session_id,
        user_id=user_id,
        pincode="560001",  # Bangalore default
    )
    db.add(user_session)

    # 2. Gender Scores
    masculine = parse_gender_score(row.get("Would You like a masculine fragrance ", ""))
    feminine = parse_gender_score(row.get("Would you like a feminine Fragrance  ", ""))
    unisex = parse_gender_score(row.get("Would you like a unisex Fragrance  ", ""))

    db.add(
        GenderScoreTable(
            session_id=session_id,
            masculine_score=masculine,
            feminine_score=feminine,
            unisex_score=unisex,
        )
    )

    # 3. Personality Fit (pr_1..pr_5)
    pr_1 = parse_personality_score(row.get(
        "You like to keep things simple, clean, and put-together. You prefer not to stand out too much but always come across as sharp and well-groomed. ", 5
    ))
    pr_2 = parse_personality_score(row.get(
        "You enjoy making an impact wherever you go. You naturally carry confidence and like being noticed for your strong and commanding presence. ", 5
    ))
    pr_3 = parse_personality_score(row.get(
        "You are warm, expressive, and enjoy meaningful connections. You like leaving a soft, memorable impression that feels inviting and attractive. ", 5
    ))
    pr_4 = parse_personality_score(row.get(
        "You are lively, fun, and bring energy into every room. You enjoy feeling fresh, vibrant, and a little spontaneous in your everyday life. ", 5
    ))
    pr_5 = parse_personality_score(row.get(
        "You prefer things that feel familiar, warm, and easy. You like to stay relaxed and enjoy scents that feel cozy and comforting throughout the day. ", 5
    ))

    db.add(
        PersonalityScoreTable(
            session_id=session_id,
            pr_1=pr_1,
            pr_2=pr_2,
            pr_3=pr_3,
            pr_4=pr_4,
            pr_5=pr_5,
        )
    )

    # 4. Perception Descriptors (p_1..p_22)
    raw_perceptions = row.get("When you enter a room, how do you want people to perceive you? ( pick at least 5)", "")
    perception_tokens = [p.strip().lower() for p in raw_perceptions.split(",") if p.strip()]

    perception_kwargs = {f"p_{i}": False for i in range(1, 23)}
    for token in perception_tokens:
        if token in PERCEPTION_MAP:
            perception_kwargs[PERCEPTION_MAP[token]] = True

    db.add(
        PerceptionScoreTable(
            session_id=session_id,
            **perception_kwargs,
        )
    )

    # 5. Occasions (oc_1..oc_44)
    raw_occasions = row.get("Where would you usually wear the perfume", "")
    occasion_tokens = [o.strip().lower() for o in raw_occasions.split(",") if o.strip()]

    occasion_kwargs = {f"oc_{i}": False for i in range(1, 45)}
    for token in occasion_tokens:
        if token in OCCASION_NAME_MAP:
            occasion_kwargs[OCCASION_NAME_MAP[token]] = True

    db.add(
        OccasionTable(
            session_id=session_id,
            **occasion_kwargs,
        )
    )

    # 6. Sensitivities
    migraine = parse_boolean(row.get("Do you frequently experience migraine attacks? ", ""))
    respiratory = parse_boolean(row.get("Do you have any respiratory conditions, such as asthma or similar breathing-related issues? ", ""))
    skin = parse_boolean(row.get("Do you have sensitive skin or a history of skin irritation from fragrance or skincare products?", ""))
    body_odour = parse_boolean(row.get("Are you concerned that certain fragrances may worsen or amplify body odour during the day? ", ""))
    strong_smells = parse_boolean(row.get("Do you find strong or overpowering fragrances uncomfortable? ", ""))

    db.add(
        SensitivityFilter(
            session_id=session_id,
            has_migraine_issues=migraine,
            has_respiratory_issues=respiratory,
            has_skin_sensitivity=skin,
            has_body_odour_concern=body_odour,
            has_strong_smell_discomfort=strong_smells,
        )
    )

    climate_code = "MMN"  # Mild, Medium Humidity, No Rain
    db.add(
        ClimateScoreTable(
            session_id=session_id,
            climate_code=climate_code,
        )
    )
    db.commit()

    # 7. Compute Accord Scores & Shortlist
    accord_scores = compute_and_store_all_accord_scores(
        session_id=session_id,
        db=db,
    )

    # 8. Prepare Canonical State
    initial_state = prepare_canonical_state(
        db=db,
        session_id=session_id,
        accord_scores=accord_scores,
    )

    # 9. Invoke 5-Agent LangGraph Pipeline
    logger.info("Executing LangGraph recommendation pipeline for %s...", name)
    final_state = recommendation_app.invoke(initial_state)

    if final_state.get("status") == "failed":
        errors = "; ".join(final_state.get("errors", []))
        raise RuntimeError(f"Pipeline failed for {name}: {errors}")

    # 10. Persist State
    persist_recommendation_state(
        db=db,
        session_id=session_id,
        user_id=user_id,
        state=final_state,
    )

    # 11. Retrieve Formatted Cart / Frontend Combinations
    cart_data = get_cart_data(db=db, session_id=session_id, user_id=user_id)
    combinations = cart_data.get("combinations", [])

    return {
        "name": name,
        "timestamp": timestamp,
        "session_id": str(session_id),
        "user_id": str(user_id),
        "shortlisted_accords": initial_state.get("shortlisted_accords", []),
        "recommendations": combinations,
    }


def run_batch(csv_path: str, limit: int | None = None) -> list[dict[str, Any]]:
    """Runs the entire CSV file through the pipeline."""
    init_database()

    with open(csv_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    if limit:
        rows = rows[:limit]

    logger.info("Starting batch processing of %d respondents from %s", len(rows), csv_path)

    results: list[dict[str, Any]] = []
    output_dir = Path(__file__).resolve().parent / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    export_json_path = output_dir / "recommendations_full.json"

    # Load existing successful results to allow fast resume
    cached_results: dict[str, dict[str, Any]] = {}
    if export_json_path.exists():
        try:
            with open(export_json_path, encoding="utf-8") as f:
                prev_data = json.load(f)
                for item in prev_data:
                    if item.get("recommendations") and not item.get("error"):
                        cached_results[item.get("name")] = item
        except Exception:
            pass

    for idx, row in enumerate(rows, 1):
        name = row.get("name", f"Respondent_{idx}").strip()
        if name in cached_results:
            print(f"\n[{idx}/{len(rows)}] Skipping {name} (already completed with 3 recommendations)")
            results.append(cached_results[name])
            continue

        db = SessionLocal()
        print(f"\n[{idx}/{len(rows)}] Processing {name}...")
        try:
            res = process_response_row(row, db)
            results.append(res)
            print(f"✓ Successfully generated 3 recommendations for {name}")
        except Exception as e:
            logger.error("Error processing %s: %s", name, e, exc_info=True)
            results.append({
                "name": name,
                "timestamp": row.get("Timestamp", ""),
                "error": str(e),
                "recommendations": [],
            })
        finally:
            db.close()

    # Export outputs
    export_json_path = output_dir / "recommendations_full.json"
    with open(export_json_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    export_csv_path = output_dir / "recommendations_summary.csv"
    export_csv(results, export_csv_path)

    export_report_path = output_dir / "recommendations_report.md"
    export_markdown_report(results, export_report_path)

    print("\n" + "=" * 80)
    print("BATCH RUN COMPLETE!")
    print(f"- Full JSON: {export_json_path}")
    print(f"- Summary CSV: {export_csv_path}")
    print(f"- Markdown Report: {export_report_path}")
    print("=" * 80)

    return results


def export_csv(results: list[dict[str, Any]], out_path: Path) -> None:
    fieldnames = [
        "Respondent",
        "Rank",
        "Fragrance Name",
        "Match Score",
        "Fragrance Family",
        "Visual Family",
        "Personality Tags",
        "Accord 1",
        "Accord 1 mL",
        "Accord 2",
        "Accord 2 mL",
        "Accord 3",
        "Accord 3 mL",
        "Total mL",
        "Short Description",
    ]

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for res in results:
            name = res.get("name", "Unknown")
            for rec in res.get("recommendations", []):
                formula = rec.get("formula", [])
                acc1 = formula[0] if len(formula) > 0 else {}
                acc2 = formula[1] if len(formula) > 1 else {}
                acc3 = formula[2] if len(formula) > 2 else {}
                total_ml = sum(a.get("volume_ml", 0.0) for a in formula)

                writer.writerow({
                    "Respondent": name,
                    "Rank": rec.get("recommendation_rank"),
                    "Fragrance Name": rec.get("combo_name"),
                    "Match Score": rec.get("match_score"),
                    "Fragrance Family": rec.get("fragrance_family"),
                    "Visual Family": rec.get("visual_family_id"),
                    "Personality Tags": ", ".join(rec.get("personality_tags", [])),
                    "Accord 1": acc1.get("accord_name"),
                    "Accord 1 mL": acc1.get("volume_ml"),
                    "Accord 2": acc2.get("accord_name"),
                    "Accord 2 mL": acc2.get("volume_ml"),
                    "Accord 3": acc3.get("accord_name"),
                    "Accord 3 mL": acc3.get("volume_ml"),
                    "Total mL": total_ml,
                    "Short Description": rec.get("description"),
                })


def export_markdown_report(results: list[dict[str, Any]], out_path: Path) -> None:
    lines = [
        "# Crafted Sprays — Top 3 Fragrance Recommendations Test Report",
        "",
        f"Total Respondents Evaluated: {len(results)}",
        "",
    ]

    for res in results:
        name = res.get("name", "Unknown")
        timestamp = res.get("timestamp", "")
        lines.append(f"## Respondent: {name} ({timestamp})")

        if "error" in res:
            lines.append(f"> ❌ **Execution Error:** {res['error']}\n")
            continue

        shortlist = ", ".join(res.get("shortlisted_accords", []))
        lines.append(f"**Top 8 Shortlisted Accords:** {shortlist}\n")

        for rec in res.get("recommendations", []):
            rank = rec.get("recommendation_rank")
            cname = rec.get("combo_name")
            score = rec.get("match_score")
            family = rec.get("fragrance_family")
            vis_id = rec.get("visual_family_id")
            tags = ", ".join(rec.get("personality_tags", []))
            desc = rec.get("description")
            formula = rec.get("formula", [])

            formula_str = " + ".join([f"{a.get('accord_name')} ({a.get('volume_ml')} mL)" for a in formula])

            lines.append(f"### Rank {rank}: {cname} (Match Score: {score}%)")
            lines.append(f"- **Fragrance Family:** `{family}` | **Visual Family:** `{vis_id}`")
            lines.append(f"- **Personality Tags:** {tags}")
            lines.append(f"- **Formula (10 mL):** {formula_str}")
            lines.append(f"- **Description:** {desc}")
            lines.append("")

        lines.append("---\n")

    out_path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    default_csv = Path(__file__).resolve().parent / "data" / "quiz_responses.csv"
    csv_file = str(default_csv)
    if len(sys.argv) > 1:
        csv_file = sys.argv[1]
    run_batch(csv_file)
