from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Dict, List

from .analytics import get_today_activity, get_weakest_skills
from .database import get_questions_for_skill, get_user_skill_states
from .graph import get_available_next_skills, get_unlocked_skills
from .recommender import recommend_next_skill
from .wrong_book import get_questions_to_retry, get_wrong_answer_summary


def _parse_dt(value: str | None):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def get_due_skills(skill_states: List[Dict], now: datetime | None = None) -> List[Dict]:
    now = now or datetime.utcnow()
    due = []
    for skill in skill_states:
        next_review = _parse_dt(skill.get("next_review"))
        if next_review is not None and next_review <= now:
            due.append(skill)
    return sorted(due, key=lambda s: (float(s.get("mastery_score", 0.0)), s.get("next_review") or ""))


def build_today_plan(conn: sqlite3.Connection, user_id: str, now: datetime | None = None) -> Dict:
    skill_states = get_user_skill_states(conn, user_id)
    due_skills = get_due_skills(skill_states, now=now)
    wrong_retry = get_questions_to_retry(conn, user_id, limit=5)
    next_skill = recommend_next_skill(skill_states)
    available = get_available_next_skills(skill_states)
    today = get_today_activity(conn, user_id, now=now)
    weakest = get_weakest_skills(conn, user_id, limit=3)

    return {
        "today": today,
        "due_skills": due_skills,
        "wrong_retry": wrong_retry,
        "next_skill": next_skill,
        "available_skills": available,
        "weakest_skills": weakest,
        "recommended_steps": [
            "先完成今日到期複習",
            "再回顧最近錯題",
            "最後學習一個已解鎖但掌握度偏低的新技能",
        ],
    }


def get_learning_candidates(conn: sqlite3.Connection, user_id: str) -> List[Dict]:
    skill_states = get_user_skill_states(conn, user_id)
    unlocked = get_unlocked_skills(skill_states)
    result = []
    for skill in unlocked:
        questions = get_questions_for_skill(conn, skill["skill_id"])
        result.append({**skill, "question_count": len(questions)})
    return sorted(result, key=lambda s: (float(s.get("mastery_score", 0.0)), int(s.get("level", 0))))


def summarize_navigation() -> List[Dict]:
    return [
        {"頁面": "Today", "用途": "告訴使用者今天要做什麼。"},
        {"頁面": "Learn", "用途": "學新技能、做單元測驗與程式碼理解題。"},
        {"頁面": "Review", "用途": "處理到期複習與錯題回顧。"},
        {"頁面": "Progress", "用途": "查看掌握度、弱點與近期學習狀態。"},
    ]
