"""Knowledge loader and inventory resolver for Agent 4: Accord Selection."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

AGENT_DIR = Path(__file__).resolve().parent
KNOWLEDGE_DIR = AGENT_DIR / "knowledge"
SKILL_DIR = AGENT_DIR / "skill"


def _normalize_accord_key(name: str) -> str:
    """Normalizes an accord name for robust matching (e.g., 'Rose and Dew' -> 'roseanddew')."""
    return re.sub(r"[^a-zA-Z0-9]", "", name).lower()


class AccordKnowledgeLoader:
    """Loads accord inventory, briefs, and skill instructions."""

    def __init__(self, knowledge_dir: Path | None = None, skill_dir: Path | None = None):
        self.knowledge_dir = knowledge_dir or KNOWLEDGE_DIR
        self.skill_dir = skill_dir or SKILL_DIR
        self._inventory = self._load_inventory()

    def _load_inventory(self) -> dict[str, dict[str, Any]]:
        """Loads inventory JSON and indexes by normalized display_name and accord_id."""
        inventory_file = self.knowledge_dir / "accord_inventory.json"
        if not inventory_file.exists():
            return {}

        data = json.loads(inventory_file.read_text(encoding="utf-8"))
        index: dict[str, dict[str, Any]] = {}

        for item in data.get("accords", []):
            disp = item.get("display_name", "")
            aid = item.get("accord_id", "")
            brief = item.get("brief_file", "")

            # Store by normalized variants
            if disp:
                index[_normalize_accord_key(disp)] = item
            if aid:
                index[_normalize_accord_key(aid)] = item

        return index

    def resolve_accord_brief(self, accord_name: str) -> tuple[str, str | None]:
        """Resolves an accord name to its canonical display name and brief markdown content."""
        norm = _normalize_accord_key(accord_name)
        item = self._inventory.get(norm)
        if not item:
            return accord_name, None

        canonical_name = item.get("display_name", accord_name)
        rel_brief = item.get("brief_file", "")
        # rel_brief is like "knowledge/accord_briefs/bergamot_blush.md"
        # We can locate it under self.knowledge_dir
        brief_filename = Path(rel_brief).name
        brief_path = self.knowledge_dir / "accord_briefs" / brief_filename

        if brief_path.exists():
            return canonical_name, brief_path.read_text(encoding="utf-8")
        return canonical_name, None

    def load_briefs_for_shortlist(self, shortlisted_accords: list[str]) -> str:
        """Loads and formats all available Accord Briefs for the shortlisted accords."""
        sections: list[str] = []
        for name in shortlisted_accords:
            canonical_name, brief_text = self.resolve_accord_brief(name)
            if brief_text:
                sections.append(f"### ACCORD BRIEF: {canonical_name}\n\n{brief_text.strip()}")
            else:
                sections.append(
                    f"### ACCORD BRIEF: {canonical_name}\n\n"
                    f"*Note: Standard character profile for {canonical_name}. Detailed supplier brief pending.*"
                )
        return "\n\n---\n\n".join(sections)

    def load_full_skill_instructions(self) -> str:
        """Loads SKILL.md, guides, and core taxonomy definitions into a single bundle."""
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

        # 3. Core Knowledge Taxonomies
        for kname in ["primary_accord_roles.md", "secondary_functional_tags.md", "selection_principles.md"]:
            kpath = self.knowledge_dir / kname
            if kpath.exists():
                parts.append(f"\n\n---\n### TAXONOMY: {kname}\n{kpath.read_text(encoding='utf-8')}")

        return "\n\n".join(parts)
