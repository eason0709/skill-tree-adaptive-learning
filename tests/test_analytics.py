from datetime import datetime

from src.core.analytics import get_overall_accuracy, get_recent_activity, get_skill_accuracy, get_today_activity, get_weakest_skills
from src.core.database import connect, ensure_user, init_db, seed_questions, seed_skills


def setup_memory_db(tmp_path):
    conn = connect(tmp_path / "test.db")
    init_db(conn)
    seed_skills(conn, "data/skills_ml.json")
    seed_questions(conn, "data/question_bank_expanded.json")
    ensure_user(conn, "u1", "User")
    return conn


def test_overall_accuracy_empty(tmp_path):
    conn = setup_memory_db(tmp_path)
    result = get_overall_accuracy(conn, "u1")

    assert result["total"] == 0
    assert result["accuracy"] == 0.0


def test_today_activity_counts_answers(tmp_path):
    conn = setup_memory_db(tmp_path)
    now = datetime(2026, 6, 15, 12, 0, 0)
    conn.execute(
        """
        INSERT INTO answers (user_id, question_id, selected_answer, is_correct, answered_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        ("u1", "q_la_001", "一筆資料的多個可量測屬性", 1, now.isoformat()),
    )
    conn.commit()

    result = get_today_activity(conn, "u1", now=now)

    assert result["total"] == 1
    assert result["correct"] == 1
    assert result["accuracy"] == 1.0


def test_skill_accuracy_and_weakest_skills(tmp_path):
    conn = setup_memory_db(tmp_path)
    rows = get_skill_accuracy(conn, "u1")
    weakest = get_weakest_skills(conn, "u1", limit=3)

    assert len(rows) >= 3
    assert len(weakest) == 3
    assert "mastery_score" in weakest[0]


def test_recent_activity_returns_requested_number_of_days(tmp_path):
    conn = setup_memory_db(tmp_path)
    result = get_recent_activity(conn, "u1", days=7, now=datetime(2026, 6, 15, 12, 0, 0))

    assert len(result) == 7
