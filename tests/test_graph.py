from src.core.graph import (
    build_skill_lookup,
    get_available_next_skills,
    get_locked_skills,
    get_prerequisite_status,
    get_unlocked_skills,
    validate_skill_graph,
)


def sample_states():
    return [
        {"skill_id": "a", "name": "A", "level": 1, "prerequisites": [], "mastery_score": 70},
        {"skill_id": "b", "name": "B", "level": 2, "prerequisites": ["a"], "mastery_score": 20},
        {"skill_id": "c", "name": "C", "level": 3, "prerequisites": ["b"], "mastery_score": 0},
    ]


def test_unlocked_and_locked_skills_follow_prerequisites():
    states = sample_states()
    unlocked_ids = {s["skill_id"] for s in get_unlocked_skills(states)}
    locked_ids = {s["skill_id"] for s in get_locked_skills(states)}

    assert unlocked_ids == {"a", "b"}
    assert locked_ids == {"c"}


def test_available_next_skills_excludes_mastered_skills():
    states = sample_states()
    states[0]["mastery_score"] = 90
    available_ids = {s["skill_id"] for s in get_available_next_skills(states)}

    assert available_ids == {"b"}


def test_prerequisite_status_reports_missing_mastery():
    states = sample_states()
    lookup = build_skill_lookup(states)
    status = get_prerequisite_status(states[2], lookup)

    assert status[0]["skill_id"] == "b"
    assert status[0]["satisfied"] is False


def test_validate_skill_graph_detects_cycle():
    states = [
        {"skill_id": "a", "name": "A", "prerequisites": ["b"]},
        {"skill_id": "b", "name": "B", "prerequisites": ["a"]},
    ]
    valid, errors = validate_skill_graph(states)

    assert valid is False
    assert errors
