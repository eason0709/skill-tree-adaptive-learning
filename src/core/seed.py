from .runtime import DB_PATH, FALLBACK_QUESTIONS_PATH, QUESTIONS_PATH, SKILLS_PATH, ROOT
from .database import connect, init_db, seed_questions, seed_skills
from .code_understanding import load_code_understanding_questions


def seed_code_understanding_questions(conn) -> None:
    """Insert code-understanding questions into the normal questions table for grading.

    The UI reads code snippets from data/code_understanding_questions.json, while
    submit_answer grades through the database. Keeping a DB row with the same
    question_id lets code-understanding questions use the same mastery and review
    pipeline as normal questions.
    """
    for q in load_code_understanding_questions(ROOT / "data" / "code_understanding_questions.json"):
        conn.execute(
            """
            INSERT OR REPLACE INTO questions
            (question_id, skill_id, question_type, difficulty, question, choices_json, answer, explanation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                q["question_id"],
                q["skill_id"],
                q.get("question_type", "code_understanding"),
                int(q.get("difficulty", 4)),
                q.get("prompt") or q.get("question", ""),
                __import__("json").dumps(q.get("choices", []), ensure_ascii=False),
                q["answer"],
                q["explanation"],
            ),
        )
    conn.commit()


def seed_database(db_path: str = str(DB_PATH)) -> None:
    conn = connect(db_path)
    init_db(conn)
    seed_skills(conn, SKILLS_PATH)
    question_path = QUESTIONS_PATH if QUESTIONS_PATH.exists() else FALLBACK_QUESTIONS_PATH
    seed_questions(conn, question_path)
    seed_code_understanding_questions(conn)
    conn.close()


if __name__ == "__main__":
    seed_database()
    print("Database initialized and seeded.")
