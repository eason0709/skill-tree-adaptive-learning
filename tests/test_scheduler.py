from datetime import datetime, timedelta

from src.core.scheduler import compute_next_review, is_due, next_interval_days


def test_wrong_answer_resets_interval():
    assert next_interval_days(10, False, 80) == 1


def test_high_mastery_extends_interval():
    assert next_interval_days(3, True, 90) == 6


def test_next_review_is_future():
    now = datetime.utcnow()
    next_review, interval = compute_next_review(now, 1, True, 70)
    assert interval >= 1
    assert next_review > now


def test_is_due_empty_date():
    assert is_due(None) is True


def test_is_due_past_date():
    past = (datetime.utcnow() - timedelta(days=1)).isoformat()
    assert is_due(past) is True
