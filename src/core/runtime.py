from __future__ import annotations

from pathlib import Path

from .database import connect, ensure_user, init_db, seed_questions, seed_skills

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "learning_app.db"
USER_ID = "demo_user"
USER_NAME = "Demo User"
SKILLS_PATH = ROOT / "data" / "skills_ml.json"
QUESTIONS_PATH = ROOT / "data" / "question_bank_expanded.json"
FALLBACK_QUESTIONS_PATH = ROOT / "data" / "questions_seed.json"


def get_connection():
    conn = connect(DB_PATH)
    init_db(conn)
    seed_skills(conn, SKILLS_PATH)
    question_path = QUESTIONS_PATH if QUESTIONS_PATH.exists() else FALLBACK_QUESTIONS_PATH
    seed_questions(conn, question_path)
    ensure_user(conn, USER_ID, USER_NAME)
    return conn
