from src.core.database import connect, ensure_user, init_db, seed_questions, seed_skills
from src.core.progress import submit_answer
from src.core.wrong_book import get_questions_to_retry, get_wrong_answer_summary, get_wrong_answers


def setup_memory_db(tmp_path):
    conn = connect(tmp_path / "test.db")
    init_db(conn)
    seed_skills(conn, "data/skills_ml.json")
    seed_questions(conn, "data/question_bank_expanded.json")
    ensure_user(conn, "u1", "User")
    return conn


def test_wrong_book_records_wrong_answer_with_explanation(tmp_path):
    conn = setup_memory_db(tmp_path)
    submit_answer(conn, "u1", "q_la_001", "模型的最終準確率")

    rows = get_wrong_answers(conn, "u1")
    summary = get_wrong_answer_summary(conn, "u1")
    retry = get_questions_to_retry(conn, "u1")

    assert len(rows) == 1
    assert rows[0]["correct_answer"] == "一筆資料的多個可量測屬性"
    assert rows[0]["explanation"]
    assert summary[0]["wrong_count"] == 1
    assert retry[0]["question_id"] == "q_la_001"
