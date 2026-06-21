from datetime import datetime, timedelta

from src.core.learning_flow import get_due_skills, summarize_navigation


def test_get_due_skills_returns_due_first():
    now = datetime(2026, 1, 10, 9, 0, 0)
    skills = [
        {"skill_id": "a", "name": "A", "mastery_score": 80, "next_review": (now + timedelta(days=1)).isoformat()},
        {"skill_id": "b", "name": "B", "mastery_score": 20, "next_review": (now - timedelta(hours=1)).isoformat()},
        {"skill_id": "c", "name": "C", "mastery_score": 10, "next_review": None},
    ]
    due = get_due_skills(skills, now=now)
    assert [s["skill_id"] for s in due] == ["b"]


def test_summarize_navigation_has_four_pages():
    pages = summarize_navigation()
    assert len(pages) == 4
    assert [p["頁面"] for p in pages] == ["Today", "Learn", "Review", "Progress"]
