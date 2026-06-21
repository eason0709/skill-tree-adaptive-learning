from datetime import datetime, timedelta


def next_interval_days(
    previous_interval_days: int,
    is_correct: bool,
    mastery_score: float,
) -> int:
    """Simple spaced repetition scheduler.

    第一版採用簡化版間隔複習：
    - 答錯：隔天複習
    - 答對且掌握度高：複習間隔加倍
    - 答對但掌握度中等：複習間隔小幅增加
    """
    previous_interval_days = max(1, int(previous_interval_days))

    if not is_correct:
        return 1
    if mastery_score >= 85:
        return min(previous_interval_days * 2, 30)
    if mastery_score >= 60:
        return min(previous_interval_days + 2, 14)
    return min(previous_interval_days + 1, 7)


def compute_next_review(
    now: datetime,
    previous_interval_days: int,
    is_correct: bool,
    mastery_score: float,
) -> tuple[datetime, int]:
    interval = next_interval_days(previous_interval_days, is_correct, mastery_score)
    return now + timedelta(days=interval), interval


def is_due(next_review_iso: str | None, now: datetime | None = None) -> bool:
    if not next_review_iso:
        return True
    now = now or datetime.utcnow()
    try:
        next_review = datetime.fromisoformat(next_review_iso)
    except ValueError:
        return True
    return next_review <= now
