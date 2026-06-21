from datetime import datetime
from typing import Dict, List, Optional

from .scheduler import is_due


def build_skill_lookup(skill_states: List[Dict]) -> Dict[str, Dict]:
    return {s["skill_id"]: s for s in skill_states}


def prerequisites_satisfied(skill: Dict, lookup: Dict[str, Dict], threshold: float = 60.0) -> bool:
    prereqs = skill.get("prerequisites", [])
    return all(lookup.get(p, {}).get("mastery_score", 0.0) >= threshold for p in prereqs)


def recommend_next_skill(skill_states: List[Dict], now: Optional[datetime] = None) -> Optional[Dict]:
    """Recommend next skill by rule.

    Priority:
    1. Due review items.
    2. Lowest-mastery unlocked skill.
    3. None if all are mastered.
    """
    now = now or datetime.utcnow()
    lookup = build_skill_lookup(skill_states)
    unlocked = [s for s in skill_states if prerequisites_satisfied(s, lookup)]
    if not unlocked:
        return None

    due_items = [s for s in unlocked if is_due(s.get("next_review"), now)]
    if due_items:
        return sorted(due_items, key=lambda s: (s["mastery_score"], s["level"], s["skill_id"]))[0]

    not_mastered = [s for s in unlocked if s["mastery_score"] < 85]
    if not_mastered:
        return sorted(not_mastered, key=lambda s: (s["mastery_score"], s["level"], s["skill_id"]))[0]

    return None
