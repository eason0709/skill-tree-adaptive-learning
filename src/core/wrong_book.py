from __future__ import annotations

import sqlite3
from typing import Dict, List


def get_wrong_answers(conn: sqlite3.Connection, user_id: str, limit: int = 100) -> List[Dict]:
    """Return wrong answer records with question, correct answer, and explanation."""
    rows = conn.execute(
        """
        SELECT a.answer_id, a.answered_at, a.selected_answer, a.is_correct,
               q.question_id, q.skill_id, q.question, q.answer AS correct_answer,
               q.explanation, q.difficulty, s.name AS skill_name
        FROM answers a
        JOIN questions q ON q.question_id = a.question_id
        JOIN skills s ON s.skill_id = q.skill_id
        WHERE a.user_id = ? AND a.is_correct = 0
        ORDER BY a.answered_at DESC, a.answer_id DESC
        LIMIT ?
        """,
        (user_id, int(limit)),
    ).fetchall()
    return [dict(row) for row in rows]


def get_wrong_answer_summary(conn: sqlite3.Connection, user_id: str) -> List[Dict]:
    """Summarize wrong answers by skill."""
    rows = conn.execute(
        """
        SELECT s.skill_id, s.name AS skill_name,
               COUNT(*) AS wrong_count,
               MAX(a.answered_at) AS last_wrong_at
        FROM answers a
        JOIN questions q ON q.question_id = a.question_id
        JOIN skills s ON s.skill_id = q.skill_id
        WHERE a.user_id = ? AND a.is_correct = 0
        GROUP BY s.skill_id, s.name
        ORDER BY wrong_count DESC, last_wrong_at DESC
        """,
        (user_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def get_questions_to_retry(conn: sqlite3.Connection, user_id: str, limit: int = 10) -> List[Dict]:
    """Select recently missed questions for retry practice."""
    rows = conn.execute(
        """
        SELECT q.*, s.name AS skill_name, MAX(a.answered_at) AS last_wrong_at, COUNT(*) AS wrong_count
        FROM answers a
        JOIN questions q ON q.question_id = a.question_id
        JOIN skills s ON s.skill_id = q.skill_id
        WHERE a.user_id = ? AND a.is_correct = 0
        GROUP BY q.question_id
        ORDER BY last_wrong_at DESC
        LIMIT ?
        """,
        (user_id, int(limit)),
    ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        import json
        item["choices"] = json.loads(item.pop("choices_json"))
        result.append(item)
    return result
