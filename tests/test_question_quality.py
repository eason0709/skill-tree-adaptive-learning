from src.core.question_quality import practical_question_ratio, summarize_question_bank


def test_summarize_question_bank_reports_first_option_ratio():
    questions = [
        {"question_id": "q1", "difficulty": 1, "question": "這是一個資料處理實務題目", "choices": ["A", "B"], "answer": "A"},
        {"question_id": "q2", "difficulty": 5, "question": "這是一個 validation 實務題目", "choices": ["A", "B"], "answer": "B"},
    ]
    summary = summarize_question_bank(questions)
    assert summary["total_questions"] == 2
    assert summary["first_option_ratio"] == 0.5
    assert summary["issue_count"] == 0


def test_practical_question_ratio_counts_keywords():
    questions = [
        {"question": "資料處理 pipeline 出現錯誤時要如何處理？"},
        {"question": "什麼是向量？"},
    ]
    assert practical_question_ratio(questions) == 0.5
