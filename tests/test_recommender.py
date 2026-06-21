from src.core.recommender import prerequisites_satisfied, recommend_next_skill


def test_prerequisites_satisfied():
    skill = {"skill_id": "b", "prerequisites": ["a"]}
    lookup = {"a": {"mastery_score": 70}}
    assert prerequisites_satisfied(skill, lookup) is True


def test_prerequisites_not_satisfied():
    skill = {"skill_id": "b", "prerequisites": ["a"]}
    lookup = {"a": {"mastery_score": 30}}
    assert prerequisites_satisfied(skill, lookup) is False


def test_recommend_lowest_unlocked_skill():
    states = [
        {"skill_id": "a", "name": "A", "level": 1, "mastery_score": 70, "prerequisites": [], "next_review": None},
        {"skill_id": "b", "name": "B", "level": 2, "mastery_score": 10, "prerequisites": ["a"], "next_review": None},
        {"skill_id": "c", "name": "C", "level": 2, "mastery_score": 0, "prerequisites": ["x"], "next_review": None},
    ]
    rec = recommend_next_skill(states)
    assert rec["skill_id"] == "b"
