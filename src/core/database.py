import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

DB_PATH = Path("learning_app.db")


def connect(db_path: Path | str = DB_PATH) -> sqlite3.Connection:
    # Streamlit may execute reruns in different threads.
    # check_same_thread=False prevents SQLite connection thread errors in this single-user MVP.
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS skills (
            skill_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT NOT NULL,
            prerequisites_json TEXT NOT NULL,
            level INTEGER NOT NULL,
            domain_id TEXT NOT NULL DEFAULT 'general',
            domain_name TEXT NOT NULL DEFAULT 'General'
        );

        CREATE TABLE IF NOT EXISTS questions (
            question_id TEXT PRIMARY KEY,
            skill_id TEXT NOT NULL,
            question_type TEXT NOT NULL,
            difficulty INTEGER NOT NULL,
            question TEXT NOT NULL,
            choices_json TEXT NOT NULL,
            answer TEXT NOT NULL,
            explanation TEXT NOT NULL,
            FOREIGN KEY(skill_id) REFERENCES skills(skill_id)
        );

        CREATE TABLE IF NOT EXISTS user_skills (
            user_id TEXT NOT NULL,
            skill_id TEXT NOT NULL,
            mastery_score REAL NOT NULL DEFAULT 0,
            attempts INTEGER NOT NULL DEFAULT 0,
            correct_attempts INTEGER NOT NULL DEFAULT 0,
            last_review TEXT,
            next_review TEXT,
            review_interval_days INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY(user_id, skill_id),
            FOREIGN KEY(user_id) REFERENCES users(user_id),
            FOREIGN KEY(skill_id) REFERENCES skills(skill_id)
        );

        CREATE TABLE IF NOT EXISTS answers (
            answer_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            question_id TEXT NOT NULL,
            selected_answer TEXT NOT NULL,
            is_correct INTEGER NOT NULL,
            answered_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(user_id),
            FOREIGN KEY(question_id) REFERENCES questions(question_id)
        );
        """
    )
    # Older local databases may not have v0.9 domain columns.
    for ddl in [
        "ALTER TABLE skills ADD COLUMN domain_id TEXT NOT NULL DEFAULT 'general'",
        "ALTER TABLE skills ADD COLUMN domain_name TEXT NOT NULL DEFAULT 'General'",
    ]:
        try:
            conn.execute(ddl)
        except sqlite3.OperationalError:
            pass
    conn.commit()


def load_json(path: Path | str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def seed_skills(conn: sqlite3.Connection, skills_path: Path | str) -> None:
    skills = load_json(skills_path)
    for s in skills:
        conn.execute(
            """
            INSERT OR REPLACE INTO skills
            (skill_id, name, description, prerequisites_json, level, domain_id, domain_name)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                s["skill_id"],
                s["name"],
                s["description"],
                json.dumps(s.get("prerequisites", []), ensure_ascii=False),
                int(s["level"]),
                s.get("domain_id", "general"),
                s.get("domain_name", "General"),
            ),
        )
    conn.commit()


def seed_questions(conn: sqlite3.Connection, questions_path: Path | str) -> None:
    questions = load_json(questions_path)
    for q in questions:
        conn.execute(
            """
            INSERT OR REPLACE INTO questions
            (question_id, skill_id, question_type, difficulty, question, choices_json, answer, explanation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                q["question_id"],
                q["skill_id"],
                q["question_type"],
                int(q["difficulty"]),
                q["question"],
                json.dumps(q["choices"], ensure_ascii=False),
                q["answer"],
                q["explanation"],
            ),
        )
    conn.commit()


def ensure_user(conn: sqlite3.Connection, user_id: str, name: str) -> None:
    now = datetime.utcnow().isoformat()
    conn.execute(
        "INSERT OR IGNORE INTO users (user_id, name, created_at) VALUES (?, ?, ?)",
        (user_id, name, now),
    )
    skill_ids = [row["skill_id"] for row in conn.execute("SELECT skill_id FROM skills")]
    for skill_id in skill_ids:
        conn.execute(
            """
            INSERT OR IGNORE INTO user_skills
            (user_id, skill_id, mastery_score, attempts, correct_attempts, review_interval_days)
            VALUES (?, ?, 0, 0, 0, 1)
            """,
            (user_id, skill_id),
        )
    conn.commit()


def rows_to_dicts(rows: List[sqlite3.Row]) -> List[Dict[str, Any]]:
    return [dict(row) for row in rows]


def get_skills(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    rows = conn.execute("SELECT * FROM skills ORDER BY domain_name, level, skill_id").fetchall()
    result = rows_to_dicts(rows)
    for row in result:
        row["prerequisites"] = json.loads(row.pop("prerequisites_json"))
    return result


def get_user_skill_states(conn: sqlite3.Connection, user_id: str) -> List[Dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT s.skill_id, s.name, s.description, s.level, s.prerequisites_json,
               s.domain_id, s.domain_name,
               us.mastery_score, us.attempts, us.correct_attempts,
               us.last_review, us.next_review, us.review_interval_days
        FROM skills s
        JOIN user_skills us ON s.skill_id = us.skill_id
        WHERE us.user_id = ?
        ORDER BY s.domain_name, s.level, s.skill_id
        """,
        (user_id,),
    ).fetchall()
    result = rows_to_dicts(rows)
    for row in result:
        row["prerequisites"] = json.loads(row.pop("prerequisites_json"))
    return result


def get_questions_for_skill(conn: sqlite3.Connection, skill_id: str) -> List[Dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM questions WHERE skill_id = ? ORDER BY difficulty, question_id",
        (skill_id,),
    ).fetchall()
    result = rows_to_dicts(rows)
    for row in result:
        row["choices"] = json.loads(row.pop("choices_json"))
    return result


def get_question(conn: sqlite3.Connection, question_id: str) -> Optional[Dict[str, Any]]:
    row = conn.execute("SELECT * FROM questions WHERE question_id = ?", (question_id,)).fetchone()
    if row is None:
        return None
    result = dict(row)
    result["choices"] = json.loads(result.pop("choices_json"))
    return result


def get_all_questions(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    rows = conn.execute("SELECT * FROM questions ORDER BY skill_id, difficulty, question_id").fetchall()
    result = rows_to_dicts(rows)
    for row in result:
        row["choices"] = json.loads(row.pop("choices_json"))
    return result
