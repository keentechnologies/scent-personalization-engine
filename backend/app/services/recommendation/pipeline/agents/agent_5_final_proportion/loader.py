"""Knowledge loader and taxonomy validator for Agent 5: Final Proportion."""

from __future__ import annotations

import re
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent
KNOWLEDGE_DIR = AGENT_DIR / "knowledge"
SKILL_DIR = AGENT_DIR / "skill"


class FinalProportionLoader:
    """Loads skill instructions, taxonomy enums, and JSON schemas for Agent 5."""

    def __init__(self, knowledge_dir: Path | None = None, skill_dir: Path | None = None):
        self.knowledge_dir = knowledge_dir or KNOWLEDGE_DIR
        self.skill_dir = skill_dir or SKILL_DIR
        self.approved_visual_families = self._load_visual_family_ids()
        self.approved_personality_tags = self._load_personality_tags()

    def _load_visual_family_ids(self) -> set[str]:
        """Parses approved visual family IDs from markdown."""
        vfile = self.knowledge_dir / "visual_family_ids.md"
        if not vfile.exists():
            return set()
        text = vfile.read_text(encoding="utf-8")
        matches = re.findall(r"-\s*`([a-z_]+)`", text)
        return set(matches)

    def _load_personality_tags(self) -> set[str]:
        """Parses approved personality tags from markdown."""
        pfile = self.knowledge_dir / "personality_tags.md"
        if not pfile.exists():
            return set()
        text = pfile.read_text(encoding="utf-8")
        matches = re.findall(r"-\s*`([a-z_]+)`", text)
        return set(matches)

    def load_full_skill_instructions(self) -> str:
        """Loads SKILL.md, guides, taxonomies, and schema into a single bundle."""
        parts: list[str] = []

        # 1. Master SKILL.md
        skill_md = self.skill_dir / "SKILL.md"
        if skill_md.exists():
            parts.append(skill_md.read_text(encoding="utf-8"))

        # 2. Guides
        guides_dir = self.skill_dir / "guides"
        if guides_dir.is_dir():
            for gfile in sorted(guides_dir.glob("*.md")):
                parts.append(f"\n\n---\n### GUIDE: {gfile.name}\n{gfile.read_text(encoding='utf-8')}")

        # 3. Knowledge Taxonomies
        for kname in [
            "checkout_output_contract.md",
            "role_to_proportion_logic.md",
            "proportioning_principles.md",
            "visual_family_ids.md",
            "personality_tags.md",
        ]:
            kpath = self.knowledge_dir / kname
            if kpath.exists():
                parts.append(f"\n\n---\n### TAXONOMY: {kname}\n{kpath.read_text(encoding='utf-8')}")

        # 4. JSON Schema
        schema_file = self.skill_dir / "schemas" / "final_recommendations.schema.json"
        if schema_file.exists():
            parts.append(f"\n\n---\n### JSON SCHEMA:\n{schema_file.read_text(encoding='utf-8')}")

        return "\n\n".join(parts)
