from src.core.mastery import mastery_label, update_mastery_score


def test_correct_answer_increases_mastery():
    assert update_mastery_score(20, True, 1) > 20


def test_wrong_answer_decreases_mastery():
    assert update_mastery_score(50, False, 1) < 50


def test_mastery_score_is_clamped():
    assert update_mastery_score(99, True, 5) == 100
    assert update_mastery_score(2, False, 1) == 0


def test_mastery_label():
    assert mastery_label(90) == "已掌握"
    assert mastery_label(65) == "接近掌握"
    assert mastery_label(35) == "需要練習"
    assert mastery_label(10) == "尚未開始"
