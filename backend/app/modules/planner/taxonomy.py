"""Official sub-skill list, loaded from config/sub_skills.json."""

import json
from dataclasses import dataclass
from pathlib import Path

CONFIG_DIR = Path(__file__).parent / "config"

SKILLS = ("reading", "listening", "writing", "speaking")
# These skills are scored per criterion; the others are scored per question.
CRITERION_SKILLS = frozenset({"writing", "speaking"})


@dataclass(frozen=True)
class SubSkill:
    id: str
    skill: str
    name: str
    weight: float  # share of its skill; weights within a skill sum to 1


def load_sub_skills(path: Path = CONFIG_DIR / "sub_skills.json") -> dict[str, SubSkill]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    return {row["id"]: SubSkill(**row) for row in rows}


SUB_SKILLS = load_sub_skills()


def criteria_for(skill: str) -> frozenset[str]:
    """Criterion codes for a skill, e.g. {"tr", "cc", "lr", "gra"} for writing."""
    return frozenset(
        s.id.split(".", 1)[1] for s in SUB_SKILLS.values() if s.skill == skill
    )
