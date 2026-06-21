from __future__ import annotations

import sqlite3
from collections import defaultdict
from datetime import datetime
from typing import Dict, List


def _parse_dt(value: str) -> datetime | None:
    try:
        return datetime.fromisoformat(value)
    except Exception:
        return None


def get_repeat_question_retention(conn: sqlite3.Connection, user_id: str) -> List[Dict]:
    """Analyze repeated attempts on the same question.

    Retention is approximated as whether the latest attempt is correct after a
    previous exposure. This is not a full user study, but it gives a first signal
    for whether practice is retained across attempts.
    """
    rows = conn.execute(
        """
        SELECT a.question_id, a.is_correct, a.answered_at,
               q.skill_id, q.question, s.name AS skill_name
        FROM answers a
        JOIN questions q ON q.question_id = a.question_id
        JOIN skills s ON s.skill_id = q.skill_id
        WHERE a.user_id = ?
        ORDER BY a.question_id, a.answered_at
        """,
        (user_id,),
    ).fetchall()
    grouped: Dict[str, List[Dict]] = defaultdict(list)
    meta: Dict[str, Dict] = {}
    for row in rows:
        item = dict(row)
        grouped[item["question_id"]].append(item)
        meta[item["question_id"]] = {
            "question_id": item["question_id"],
            "skill_id": item["skill_id"],
            "skill_name": item["skill_name"],
            "question": item["question"],
        }

    result: List[Dict] = []
    for qid, attempts in grouped.items():
        if len(attempts) < 2:
            continue
        first_dt = _parse_dt(attempts[0]["answered_at"])
        last_dt = _parse_dt(attempts[-1]["answered_at"])
        gap_hours = None
        if first_dt and last_dt:
            gap_hours = (last_dt - first_dt).total_seconds() / 3600
        first_correct = bool(attempts[0]["is_correct"])
        last_correct = bool(attempts[-1]["is_correct"])
        row = dict(meta[qid])
        row.update(
            {
                "attempts": len(attempts),
                "first_correct": first_correct,
                "last_correct": last_correct,
                "improved": (not first_correct) and last_correct,
                "forgotten": first_correct and (not last_correct),
                "gap_hours": gap_hours,
            }
        )
        result.append(row)
    return sorted(result, key=lambda r: (r["last_correct"], -(r["gap_hours"] or 0)))


def summarize_retention(rows: List[Dict]) -> Dict:
    total = len(rows)
    if total == 0:
        return {"repeated_questions": 0, "latest_correct_rate": 0.0, "improved_count": 0, "forgotten_count": 0}
    latest_correct = sum(1 for r in rows if r["last_correct"])
    improved = sum(1 for r in rows if r["improved"])
    forgotten = sum(1 for r in rows if r["forgotten"])
    return {
        "repeated_questions": total,
        "latest_correct_rate": latest_correct / total,
        "improved_count": improved,
        "forgotten_count": forgotten,
    }
