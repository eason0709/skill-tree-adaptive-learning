from src.core.database import connect, ensure_user, init_db, seed_questions, seed_skills
from src.core.retention import get_repeat_question_retention, summarize_retention


def setup_memory_db(tmp_path):
    conn = connect(tmp_path / "test.db")
    init_db(conn)
    seed_skills(conn, "data/skills_ml.json")
    seed_questions(conn, "data/question_bank_expanded.json")
    ensure_user(conn, "u1", "User")
    return conn


def test_repeat_question_retention_detects_improvement(tmp_path):
    conn = setup_memory_db(tmp_path)
    conn.execute(
        "INSERT INTO answers (user_id, question_id, selected_answer, is_correct, answered_at) VALUES (?, ?, ?, ?, ?)",
        ("u1", "q_la_001", "錯誤答案", 0, "2026-06-01T00:00:00"),
    )
    conn.execute(
        "INSERT INTO answers (user_id, question_id, selected_answer, is_correct, answered_at) VALUES (?, ?, ?, ?, ?)",
        ("u1", "q_la_001", "一筆資料的多個可量測屬性", 1, "2026-06-08T00:00:00"),
    )
    conn.commit()

    rows = get_repeat_question_retention(conn, "u1")
    summary = summarize_retention(rows)

    assert len(rows) == 1
    assert rows[0]["improved"] is True
    assert summary["improved_count"] == 1
