from __future__ import annotations

import sqlite3
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def get_overall_accuracy(conn: sqlite3.Connection, user_id: str) -> Dict:
    row = conn.execute(
        """
        SELECT COUNT(*) AS total, COALESCE(SUM(is_correct), 0) AS correct
        FROM answers
        WHERE user_id = ?
        """,
        (user_id,),
    ).fetchone()
    total = int(row["total"])
    correct = int(row["correct"])
    accuracy = correct / total if total else 0.0
    return {"total": total, "correct": correct, "accuracy": accuracy}


def get_skill_accuracy(conn: sqlite3.Connection, user_id: str) -> List[Dict]:
    rows = conn.execute(
        """
        SELECT s.skill_id, s.name, s.domain_id, s.domain_name,
               COUNT(a.answer_id) AS attempts,
               COALESCE(SUM(a.is_correct), 0) AS correct,
               us.mastery_score
        FROM skills s
        JOIN user_skills us ON us.skill_id = s.skill_id AND us.user_id = ?
        LEFT JOIN questions q ON q.skill_id = s.skill_id
        LEFT JOIN answers a ON a.question_id = q.question_id AND a.user_id = ?
        GROUP BY s.skill_id, s.name, s.domain_id, s.domain_name, us.mastery_score
        ORDER BY s.domain_name, s.level, s.skill_id
        """,
        (user_id, user_id),
    ).fetchall()
    result = []
    for row in rows:
        attempts = int(row["attempts"])
        correct = int(row["correct"])
        result.append(
            {
                "skill_id": row["skill_id"],
                "name": row["name"],
                "domain_id": row["domain_id"],
                "domain_name": row["domain_name"],
                "attempts": attempts,
                "correct": correct,
                "accuracy": correct / attempts if attempts else 0.0,
                "mastery_score": float(row["mastery_score"]),
            }
        )
    return result


def get_weakest_skills(conn: sqlite3.Connection, user_id: str, limit: int = 5) -> List[Dict]:
    skills = get_skill_accuracy(conn, user_id)
    ranked = sorted(skills, key=lambda item: (item["mastery_score"], item["accuracy"], -item["attempts"]))
    return ranked[:limit]


def get_today_activity(conn: sqlite3.Connection, user_id: str, now: datetime | None = None) -> Dict:
    now = now or datetime.utcnow()
    start = datetime(now.year, now.month, now.day)
    end = start + timedelta(days=1)
    row = conn.execute(
        """
        SELECT COUNT(*) AS total, COALESCE(SUM(is_correct), 0) AS correct
        FROM answers
        WHERE user_id = ? AND answered_at >= ? AND answered_at < ?
        """,
        (user_id, start.isoformat(), end.isoformat()),
    ).fetchone()
    total = int(row["total"])
    correct = int(row["correct"])
    return {
        "date": start.date().isoformat(),
        "total": total,
        "correct": correct,
        "accuracy": correct / total if total else 0.0,
    }


def get_recent_activity(conn: sqlite3.Connection, user_id: str, days: int = 7, now: datetime | None = None) -> List[Dict]:
    now = now or datetime.utcnow()
    start_date = datetime(now.year, now.month, now.day) - timedelta(days=days - 1)
    rows = conn.execute(
        """
        SELECT answered_at, is_correct
        FROM answers
        WHERE user_id = ? AND answered_at >= ?
        ORDER BY answered_at
        """,
        (user_id, start_date.isoformat()),
    ).fetchall()

    bucket: Dict[str, Dict[str, int]] = defaultdict(lambda: {"total": 0, "correct": 0})
    for offset in range(days):
        day = (start_date + timedelta(days=offset)).date().isoformat()
        bucket[day]

    for row in rows:
        dt = _parse_datetime(row["answered_at"])
        if dt is None:
            continue
        day = dt.date().isoformat()
        bucket[day]["total"] += 1
        bucket[day]["correct"] += int(row["is_correct"])

    result = []
    for day in sorted(bucket):
        total = bucket[day]["total"]
        correct = bucket[day]["correct"]
        result.append(
            {
                "date": day,
                "total": total,
                "correct": correct,
                "accuracy": correct / total if total else 0.0,
            }
        )
    return result


def get_domain_mastery(conn: sqlite3.Connection, user_id: str) -> List[Dict]:
    """Aggregate mastery and activity by v0.9 domain."""
    rows = conn.execute(
        """
        SELECT s.domain_id, s.domain_name,
               COUNT(DISTINCT s.skill_id) AS skill_count,
               AVG(us.mastery_score) AS avg_mastery,
               COUNT(a.answer_id) AS attempts,
               COALESCE(SUM(a.is_correct), 0) AS correct
        FROM skills s
        JOIN user_skills us ON us.skill_id = s.skill_id AND us.user_id = ?
        LEFT JOIN questions q ON q.skill_id = s.skill_id
        LEFT JOIN answers a ON a.question_id = q.question_id AND a.user_id = ?
        GROUP BY s.domain_id, s.domain_name
        ORDER BY s.domain_name
        """,
        (user_id, user_id),
    ).fetchall()
    result = []
    for row in rows:
        attempts = int(row["attempts"])
        correct = int(row["correct"])
        result.append({
            "domain_id": row["domain_id"],
            "domain_name": row["domain_name"],
            "skill_count": int(row["skill_count"]),
            "avg_mastery": float(row["avg_mastery"] or 0.0),
            "attempts": attempts,
            "correct": correct,
            "accuracy": correct / attempts if attempts else 0.0,
        })
    return result
