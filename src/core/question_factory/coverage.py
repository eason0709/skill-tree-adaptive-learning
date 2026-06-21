from __future__ import annotations

from collections import Counter, defaultdict
from typing import Dict, Iterable, List


def build_coverage_report(questions: Iterable[Dict], min_types_per_skill: int = 3, min_hard_per_skill: int = 1) -> Dict:
    qlist = list(questions)
    by_skill: Dict[str, Counter] = defaultdict(Counter)
    domain_counts: Counter = Counter()
    hard_by_skill: Counter = Counter()
    type_counts: Counter = Counter()
    difficulty_counts: Counter = Counter()

    for q in qlist:
        skill = q.get("skill_id", "unknown")
        qtype = q.get("question_type", "unknown")
        difficulty = int(q.get("difficulty", 0) or 0)
        by_skill[skill][qtype] += 1
        domain_counts[q.get("domain_name") or q.get("domain_id") or "unknown"] += 1
        type_counts[qtype] += 1
        difficulty_counts[difficulty] += 1
        if difficulty >= 4:
            hard_by_skill[skill] += 1

    skill_rows: List[Dict] = []
    for skill, counts in sorted(by_skill.items()):
        type_coverage = len(counts)
        hard_count = hard_by_skill[skill]
        skill_rows.append({
            "skill_id": skill,
            "total_questions": sum(counts.values()),
            "type_coverage": type_coverage,
            "hard_questions": hard_count,
            "status": "ok" if type_coverage >= min_types_per_skill and hard_count >= min_hard_per_skill else "needs_more",
            "types": dict(counts),
        })

    return {
        "total_questions": len(qlist),
        "domain_counts": dict(domain_counts),
        "question_type_counts": dict(type_counts),
        "difficulty_counts": dict(sorted(difficulty_counts.items())),
        "skill_coverage": skill_rows,
    }
