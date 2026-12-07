"""Deterministic Python Mapper for Agent 2 (Emotional Intent).

Maps user perception descriptor selections against personality scores
using 05_perception_personality.csv and 06_emotional_classification.csv.
No AI is used here - this is 100% deterministic calculation and lookup.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

MAPPINGS_DIR = Path(__file__).resolve().parent / "mappings"

PERCEPTION_FIELDS = [
    "professional",
    "approachable",
    "confident",
    "commanding",
    "effortless",
    "refined",
    "elite",
    "grounded",
    "dependable",
    "mature",
    "youthful",
    "romantic",
    "mysterious",
    "bold",
    "expressive",
    "subtle",
    "fresh",
    "light",
    "energizing",
    "rich",
    "attractive",
    "warm",
    "intimate",
]


class Agent2Mapper:
    """Calculates perception support scores and routes emotional classifications."""

    def __init__(self, mappings_dir: Path | None = None) -> None:
        self.mappings_dir = mappings_dir or MAPPINGS_DIR
        self._load_mappings()

    def _load_mappings(self) -> None:
        # 1. Perception to Personality weights mapping
        self.perception_weights: dict[str, dict[str, Any]] = {}
        with open(self.mappings_dir / "05_perception_personality.csv", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                desc = row["perception_descriptive"].strip().lower()
                self.perception_weights[desc] = {
                    "primary_type": row.get("primary_type", "").strip().lower(),
                    "primary_weight": float(row.get("primary_weight", 0.0) or 0.0),
                    "secondary_type": row.get("secondary_type", "").strip().lower(),
                    "secondary_weight": float(row.get("secondary_weight", 0.0) or 0.0),
                    "tertiary_type": row.get("tertiary_type", "").strip().lower(),
                    "tertiary_weight": float(row.get("tertiary_weight", 0.0) or 0.0),
                    "rationale": row.get("rationale", "").strip(),
                }

        # 2. Emotional classification and routing ranges
        self.classification_ranges: list[dict[str, Any]] = []
        with open(self.mappings_dir / "06_emotional_classification.csv", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                self.classification_ranges.append({
                    "min_score": float(row["min_score"]),
                    "max_score": float(row["max_score"]),
                    "classification": row["classification"].strip(),
                    "question_assignment": row["question_assignment"].strip(),
                    "agent_meaning": row["agent_meaning"].strip(),
                })

    def calculate_support_score(
        self,
        descriptive: str,
        personality_scores: dict[str, float],
    ) -> float:
        """Calculates 0-100 support score based on personality alignment."""
        desc_key = descriptive.strip().lower()
        mapping = self.perception_weights.get(desc_key)
        if not mapping:
            return 50.0

        score = 0.0

        p_type = mapping["primary_type"]
        if p_type and p_type != "null":
            score += personality_scores.get(p_type, 0.0) * mapping["primary_weight"]

        s_type = mapping["secondary_type"]
        if s_type and s_type != "null":
            score += personality_scores.get(s_type, 0.0) * mapping["secondary_weight"]

        t_type = mapping["tertiary_type"]
        if t_type and t_type != "null":
            score += personality_scores.get(t_type, 0.0) * mapping["tertiary_weight"]

        return round(score, 4)

    def classify_support_score(self, support_score: float) -> dict[str, str]:
        """Maps support score into classification and question_assignment routing."""
        for item in self.classification_ranges:
            if item["min_score"] <= support_score <= item["max_score"]:
                return {
                    "classification": item["classification"],
                    "question_assignment": item["question_assignment"],
                    "agent_meaning": item["agent_meaning"],
                }
        return {
            "classification": "supporting_emotion",
            "question_assignment": "both",
            "agent_meaning": "A quality consistent with the profile.",
        }

    def map_perception_descriptives(
        self,
        selected_descriptives: list[str] | dict[str, bool],
        personality_scores: dict[str, float],
    ) -> list[dict[str, Any]]:
        """Produces canonical perception_descriptives list for Agent 2."""
        # Normalize inputs: either a list of selected strings, or a dict of flag -> bool
        if isinstance(selected_descriptives, dict):
            active_descriptors = [
                k for k, v in selected_descriptives.items() if bool(v)
            ]
        else:
            active_descriptors = list(selected_descriptives)

        result: list[dict[str, Any]] = []
        for desc in active_descriptors:
            desc_clean = desc.strip().lower()
            support_score = self.calculate_support_score(desc_clean, personality_scores)
            classification_info = self.classify_support_score(support_score)

            result.append({
                "descriptive": desc_clean,
                "selected": True,
                "support_score": support_score,
                "classification": classification_info["classification"],
                "question_assignment": classification_info["question_assignment"],
                "agent_meaning": classification_info["agent_meaning"],
            })

        return result

    def prepare_input(
        self,
        request_id: str,
        selected_descriptives: list[str] | dict[str, bool],
        personality_scores: dict[str, float],
    ) -> dict[str, Any]:
        """Assembles the complete canonical payload needed by Agent 2."""
        return {
            "request_id": request_id,
            "perception_descriptives": self.map_perception_descriptives(
                selected_descriptives,
                personality_scores,
            ),
        }
