from src.core.quiz_session import QuizState, build_quiz_question_ids


def test_quiz_state_score_and_progress():
    quiz = QuizState(question_ids=["q1", "q2"])
    assert quiz.current_question_id == "q1"
    quiz.add_result("q1", "A", True)
    assert quiz.current_question_id == "q2"
    quiz.add_result("q2", "B", False)
    assert quiz.is_finished
    assert quiz.score()["accuracy"] == 0.5


def test_build_quiz_question_ids_filters_difficulty():
    questions = [
        {"question_id": "q1", "difficulty": 1, "question": "basic"},
        {"question_id": "q2", "difficulty": 4, "question": "資料 validation 實務"},
        {"question_id": "q3", "difficulty": 5, "question": "deployment production 錯誤"},
    ]
    ids = build_quiz_question_ids(questions, num_questions=2, min_difficulty=4, practical_only=True, seed=1)
    assert set(ids).issubset({"q2", "q3"})
    assert len(ids) == 2
