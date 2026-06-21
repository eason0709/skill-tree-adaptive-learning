import json
from pathlib import Path

from src.core.database import connect, ensure_user, get_user_skill_states, init_db, seed_questions, seed_skills
from src.core.analytics import get_domain_mastery
from src.core.question_factory.coverage import build_coverage_report


def test_v09_skill_domains_are_seeded(tmp_path):
    conn = connect(tmp_path / "test.db")
    init_db(conn)
    seed_skills(conn, "data/skills_ml.json")
    seed_questions(conn, "data/question_bank_expanded.json")
    ensure_user(conn, "u1", "User")

    states = get_user_skill_states(conn, "u1")
    domains = {row["domain_name"] for row in states}

    assert len(states) >= 30
    assert len(domains) >= 6
    assert "Pandas 資料處理" in domains
    assert "ML 上線與維護" in domains


def test_v09_question_bank_scale_and_domain_coverage():
    questions = json.loads(Path("data/question_bank_expanded.json").read_text(encoding="utf-8"))
    report = build_coverage_report(questions)

    assert len(questions) >= 300
    assert len(report["domain_counts"]) >= 6
    assert len(report["question_type_counts"]) >= 6
