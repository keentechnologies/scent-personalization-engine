"""Deterministic Python Mapper for Agent 1 (Target User).

Converts raw user quiz inputs into canonical facts using the 5 Agent 1 mapping CSVs.
No AI is used here - this is 100% deterministic lookup.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

MAPPINGS_DIR = Path(__file__).resolve().parent / "mappings"

PERSONALITY_FIELDS = [
    "minimalist_professional",
    "power_player",
    "romantic_charmer",
    "playful_energiser",
    "comfort_seeker",
]

SENSITIVITY_FIELDS = [
    "migraine",
    "respiratory_irritation",
    "skin_sensitivity",
    "body_odour_amplification",
    "strong_intense_smells",
]


class Agent1Mapper:
    """Loads and applies the 5 deterministic mapping CSVs for Agent 1."""

    def __init__(self, mappings_dir: Path | None = None) -> None:
        self.mappings_dir = mappings_dir or MAPPINGS_DIR
        self._load_mappings()

    def _load_mappings(self) -> None:
        # 1. Personality score buckets
        self.score_buckets: list[dict[str, Any]] = []
        with open(self.mappings_dir / "01_personality_score_buckets.csv", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                self.score_buckets.append({
                    "min_score": float(row["min_score"]),
                    "max_score": float(row["max_score"]),
                    "bucket": row["bucket"].strip(),
                    "agent_priority": row["agent_priority"].strip(),
                })

        # 2. Personality interpretations
        self.personality_interpretations: dict[tuple[str, str], str] = {}
        with open(self.mappings_dir / "02_personality_interpretations.csv", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                key = (row["personality_type"].strip(), row["score_bucket"].strip())
                self.personality_interpretations[key] = row["mapped_interpretation"].strip()

        # 3. Occasion where worn
        self.occasion_where: dict[str, str] = {}
        with open(self.mappings_dir / "03_occasion_where.csv", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                self.occasion_where[row["occasion"].strip()] = row["where_worn"].strip()

        # 4. Occasion application & refresh
        self.occasion_app: dict[str, dict[str, Any]] = {}
        with open(self.mappings_dir / "04_occasion_application.csv", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                self.occasion_app[row["occasion"].strip()] = {
                    "primary_application": row["primary_application"].strip(),
                    "refresh_allowed": str(row["refresh_allowed"]).strip().lower() in {"true", "1", "yes"},
                    "refresh_condition": row.get("refresh_condition", "").strip(),
                }

        # 5. Sensitivity context
        self.sensitivity_context: dict[tuple[str, bool], str] = {}
        with open(self.mappings_dir / "07_sensitivity_context.csv", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                val_bool = str(row["value"]).strip().lower() in {"true", "1", "yes"}
                key = (row["sensitivity"].strip(), val_bool)
                self.sensitivity_context[key] = row["agent_context"].strip()

    def get_score_bucket(self, score: float) -> str:
        """Finds the bucket (weak, minor, moderate, strong, very_strong) for a 0-100 score."""
        for b in self.score_buckets:
            if b["min_score"] <= score <= b["max_score"]:
                return b["bucket"]
        return "moderate"

    def map_personality(self, scores: dict[str, float]) -> list[dict[str, Any]]:
        """Maps 5 raw personality scores into canonical structured objects with interpretations."""
        result = []
        for p_type in PERSONALITY_FIELDS:
            raw_score = float(scores.get(p_type, 0.0))
            bucket = self.get_score_bucket(raw_score)
            interpretation = self.personality_interpretations.get(
                (p_type, bucket),
                f"The wearer presents {p_type} traits at a {bucket} level."
            )
            result.append({
                "personality_type": p_type,
                "score": raw_score,
                "maximum_score": 100.0,
                "normalized_score": raw_score,
                "score_bucket": bucket,
                "mapped_interpretation": interpretation,
            })
        return result

    def map_occasions(self, selected_occasions: list[str]) -> list[dict[str, Any]]:
        """Maps selected occasion identifiers to physical settings and application timing."""
        result = []
        for occ in selected_occasions:
            occ_key = occ.strip().lower()
            where_worn = self.occasion_where.get(occ_key, "Routine settings.")
            app_info = self.occasion_app.get(occ_key, {
                "primary_application": "After getting ready.",
                "refresh_allowed": False,
                "refresh_condition": "",
            })
            result.append({
                "occasion": occ_key,
                "where_worn": where_worn,
                "primary_application": app_info["primary_application"],
                "refresh_allowed": app_info["refresh_allowed"],
                "refresh_condition": app_info["refresh_condition"],
            })
        return result

    def map_sensitivities(self, sensitivities: dict[str, bool]) -> dict[str, Any]:
        """Maps sensitivity flags into safe context statements."""
        result = {}
        for s_type in SENSITIVITY_FIELDS:
            flag_val = bool(sensitivities.get(s_type, False))
            context_str = self.sensitivity_context.get(
                (s_type, flag_val),
                f"No specific concerns for {s_type} reported." if not flag_val else f"{s_type} reported."
            )
            result[s_type] = {
                "value": flag_val,
                "agent_context": context_str,
            }
        return result

    def map_climate(self, climate_input: dict[str, Any] | str) -> dict[str, Any]:
        """Normalizes climate fields."""
        if isinstance(climate_input, dict):
            return {
                "temperature": str(climate_input.get("temperature", "mild")).lower(),
                "humidity": str(climate_input.get("humidity", "moderate")).lower(),
                "rain": str(climate_input.get("rain", "low")).lower(),
                "climate_state": str(climate_input.get("climate_state", "mild_moderate")).lower(),
            }
        return {
            "temperature": "mild",
            "humidity": "moderate",
            "rain": "low",
            "climate_state": str(climate_input).lower(),
        }

    def prepare_input(
        self,
        request_id: str,
        personality_scores: dict[str, float],
        occasions: list[str],
        climate: dict[str, Any] | str,
        sensitivities: dict[str, bool],
    ) -> dict[str, Any]:
        """Assembles the complete canonical payload needed by Agent 1."""
        return {
            "request_id": request_id,
            "personality": self.map_personality(personality_scores),
            "occasions": self.map_occasions(occasions),
            "climate": self.map_climate(climate),
            "sensitivity": self.map_sensitivities(sensitivities),
        }
