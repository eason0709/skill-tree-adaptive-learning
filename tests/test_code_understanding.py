from src.core.code_understanding import load_code_understanding_questions, validate_code_understanding_questions, get_code_questions_by_skill


def test_code_understanding_questions_valid():
    questions = load_code_understanding_questions()
    assert len(questions) >= 5
    issues = validate_code_understanding_questions(questions)
    assert issues == []


def test_code_questions_have_code_and_fixed_code():
    questions = load_code_understanding_questions()
    assert all(q["code"].strip() for q in questions)
    assert any(q.get("fixed_code") for q in questions)


def test_filter_code_questions_by_skill():
    questions = get_code_questions_by_skill("data_preprocessing", min_difficulty=4)
    assert questions
    assert all(q["skill_id"] == "data_preprocessing" for q in questions)
    assert all(int(q["difficulty"]) >= 4 for q in questions)
