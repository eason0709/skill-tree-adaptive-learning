import sqlite3
from datetime import datetime
from typing import Dict

from .database import get_question
from .mastery import update_mastery_score
from .scheduler import compute_next_review


def submit_answer(
    conn: sqlite3.Connection,
    user_id: str,
    question_id: str,
    selected_answer: str,
) -> Dict:
    question = get_question(conn, question_id)
    if question is None:
        raise ValueError(f"Question not found: {question_id}")

    is_correct = selected_answer == question["answer"]
    now = datetime.utcnow()

    state = conn.execute(
        """
        SELECT mastery_score, attempts, correct_attempts, review_interval_days
        FROM user_skills
        WHERE user_id = ? AND skill_id = ?
        """,
        (user_id, question["skill_id"]),
    ).fetchone()
    if state is None:
        raise ValueError("User skill state not initialized. Run ensure_user first.")

    new_mastery = update_mastery_score(
        current_score=float(state["mastery_score"]),
        is_correct=is_correct,
        difficulty=int(question["difficulty"]),
    )
    next_review, interval = compute_next_review(
        now=now,
        previous_interval_days=int(state["review_interval_days"]),
        is_correct=is_correct,
        mastery_score=new_mastery,
    )

    conn.execute(
        """
        INSERT INTO answers
        (user_id, question_id, selected_answer, is_correct, answered_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, question_id, selected_answer, int(is_correct), now.isoformat()),
    )

    conn.execute(
        """
        UPDATE user_skills
        SET mastery_score = ?,
            attempts = attempts + 1,
            correct_attempts = correct_attempts + ?,
            last_review = ?,
            next_review = ?,
            review_interval_days = ?
        WHERE user_id = ? AND skill_id = ?
        """,
        (
            new_mastery,
            int(is_correct),
            now.isoformat(),
            next_review.isoformat(),
            interval,
            user_id,
            question["skill_id"],
        ),
    )
    conn.commit()

    return {
        "is_correct": is_correct,
        "correct_answer": question["answer"],
        "explanation": question["explanation"],
        "new_mastery": new_mastery,
        "next_review": next_review.isoformat(),
        "review_interval_days": interval,
    }
