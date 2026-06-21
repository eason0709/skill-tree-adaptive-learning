from src.core.question_utils import answer_position_distribution, select_question, shuffle_choices, validate_questions


def test_shuffle_choices_keeps_all_options_and_changes_order_with_nonce():
    choices = ["A", "B", "C", "D"]
    shuffled_1 = shuffle_choices("q1", choices, nonce=1)
    shuffled_2 = shuffle_choices("q1", choices, nonce=2)
    assert sorted(shuffled_1) == sorted(choices)
    assert sorted(shuffled_2) == sorted(choices)
    assert shuffled_1 != choices or shuffled_2 != choices


def test_validate_questions_detects_answer_not_in_choices():
    questions = [
        {
            "question_id": "q_bad",
            "skill_id": "skill",
            "difficulty": 3,
            "question": "這是一個足夠長的題目文字。",
            "choices": ["A", "B", "C", "D"],
            "answer": "E",
        }
    ]
    issues = validate_questions(questions)
    assert any(issue.issue_type == "answer_not_in_choices" for issue in issues)


def test_select_question_respects_minimum_difficulty_when_available():
    questions = [
        {"question_id": "easy", "difficulty": 1, "question": "easy", "choices": ["A", "B"], "answer": "A"},
        {"question_id": "hard", "difficulty": 5, "question": "hard", "choices": ["A", "B"], "answer": "A"},
    ]
    selected = select_question(questions, target_difficulty=4)
    assert selected["question_id"] == "hard"


def test_answer_position_distribution_counts_positions():
    questions = [
        {"choices": ["A", "B"], "answer": "A"},
        {"choices": ["A", "B"], "answer": "B"},
    ]
    assert answer_position_distribution(questions) == {0: 1, 1: 1}
