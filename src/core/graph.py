from __future__ import annotations

from collections import defaultdict, deque
from typing import Dict, Iterable, List, Set, Tuple


DEFAULT_UNLOCK_THRESHOLD = 60.0


def build_skill_lookup(skill_states: Iterable[Dict]) -> Dict[str, Dict]:
    return {skill["skill_id"]: skill for skill in skill_states}


def get_prerequisite_status(
    skill: Dict,
    lookup: Dict[str, Dict],
    threshold: float = DEFAULT_UNLOCK_THRESHOLD,
) -> List[Dict]:
    """Return prerequisite mastery status for one skill."""
    status = []
    for prereq_id in skill.get("prerequisites", []):
        prereq = lookup.get(prereq_id)
        mastery = float(prereq.get("mastery_score", 0.0)) if prereq else 0.0
        status.append(
            {
                "skill_id": prereq_id,
                "name": prereq.get("name", prereq_id) if prereq else prereq_id,
                "mastery_score": mastery,
                "satisfied": mastery >= threshold,
            }
        )
    return status


def is_skill_unlocked(
    skill: Dict,
    lookup: Dict[str, Dict],
    threshold: float = DEFAULT_UNLOCK_THRESHOLD,
) -> bool:
    return all(item["satisfied"] for item in get_prerequisite_status(skill, lookup, threshold))


def get_unlocked_skills(
    skill_states: List[Dict],
    threshold: float = DEFAULT_UNLOCK_THRESHOLD,
) -> List[Dict]:
    lookup = build_skill_lookup(skill_states)
    return [skill for skill in skill_states if is_skill_unlocked(skill, lookup, threshold)]


def get_locked_skills(
    skill_states: List[Dict],
    threshold: float = DEFAULT_UNLOCK_THRESHOLD,
) -> List[Dict]:
    lookup = build_skill_lookup(skill_states)
    return [skill for skill in skill_states if not is_skill_unlocked(skill, lookup, threshold)]


def get_available_next_skills(
    skill_states: List[Dict],
    threshold: float = DEFAULT_UNLOCK_THRESHOLD,
    mastery_target: float = 85.0,
) -> List[Dict]:
    """Return unlocked skills that are not yet mastered."""
    unlocked = get_unlocked_skills(skill_states, threshold)
    return [skill for skill in unlocked if float(skill.get("mastery_score", 0.0)) < mastery_target]


def build_children_map(skill_states: Iterable[Dict]) -> Dict[str, List[str]]:
    children: Dict[str, List[str]] = defaultdict(list)
    for skill in skill_states:
        for prereq_id in skill.get("prerequisites", []):
            children[prereq_id].append(skill["skill_id"])
    return {key: sorted(value) for key, value in children.items()}


def validate_skill_graph(skill_states: List[Dict]) -> Tuple[bool, List[str]]:
    """Validate missing prerequisites and cyclic dependencies.

    Returns:
        (is_valid, errors)
    """
    errors: List[str] = []
    skill_ids: Set[str] = {skill["skill_id"] for skill in skill_states}

    for skill in skill_states:
        for prereq_id in skill.get("prerequisites", []):
            if prereq_id not in skill_ids:
                errors.append(f"{skill['skill_id']} has missing prerequisite: {prereq_id}")

    graph: Dict[str, List[str]] = {skill["skill_id"]: list(skill.get("prerequisites", [])) for skill in skill_states}
    visiting: Set[str] = set()
    visited: Set[str] = set()

    def dfs(node: str) -> None:
        if node in visiting:
            errors.append(f"Cycle detected around skill: {node}")
            return
        if node in visited:
            return
        visiting.add(node)
        for prereq in graph.get(node, []):
            if prereq in graph:
                dfs(prereq)
        visiting.remove(node)
        visited.add(node)

    for skill_id in graph:
        dfs(skill_id)

    return len(errors) == 0, errors


def format_tree_rows(skill_states: List[Dict]) -> List[Dict]:
    """Create display rows for a level-sorted skill tree table."""
    lookup = build_skill_lookup(skill_states)
    rows = []
    for skill in sorted(skill_states, key=lambda s: (int(s.get("level", 0)), s["skill_id"])):
        unlocked = is_skill_unlocked(skill, lookup)
        prereq_status = get_prerequisite_status(skill, lookup)
        missing = [item["name"] for item in prereq_status if not item["satisfied"]]
        rows.append(
            {
                "子領域": skill.get("domain_name", "General"),
                "等級": int(skill.get("level", 0)),
                "技能": skill["name"],
                "技能ID": skill["skill_id"],
                "掌握度": round(float(skill.get("mastery_score", 0.0)), 1),
                "狀態": "已解鎖" if unlocked else "未解鎖",
                "未滿足前置技能": "、".join(missing) if missing else "無",
            }
        )
    return rows
