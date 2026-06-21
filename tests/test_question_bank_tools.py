from src.core.question_bank_tools import find_duplicate_risks, normalize_text, summarize_question_types, text_similarity


def test_normalize_text_removes_spaces_and_punctuation():
    assert normalize_text(" 資料 洩漏！") == "資料洩漏"


def test_text_similarity_detects_similar_questions():
    a = "validation 分數很高但上線後變差，可能原因是什麼？"
    b = "validation 分數很高，上線後表現下降，最可能原因？"
    assert text_similarity(a, b) > 0.55


def test_duplicate_risks_same_skill():
    questions = [
        {"question_id": "a", "skill_id": "s", "question_type": "data_case", "question": "資料洩漏會造成什麼問題？"},
        {"question_id": "b", "skill_id": "s", "question_type": "data_case", "question": "資料洩漏會造成什麼風險？"},
    ]
    assert find_duplicate_risks(questions, threshold=0.5)


def test_summarize_question_types():
    assert summarize_question_types([{"question_type": "a"}, {"question_type": "a"}, {"question_type": "b"}]) == {"a": 2, "b": 1}
