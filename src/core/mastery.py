from dataclasses import dataclass


@dataclass(frozen=True)
class MasteryUpdateConfig:
    correct_gain: float = 12.0
    incorrect_penalty: float = 8.0
    difficulty_bonus: float = 2.0
    min_score: float = 0.0
    max_score: float = 100.0


def clamp(value: float, lower: float = 0.0, upper: float = 100.0) -> float:
    return max(lower, min(upper, value))


def update_mastery_score(
    current_score: float,
    is_correct: bool,
    difficulty: int,
    config: MasteryUpdateConfig | None = None,
) -> float:
    """Rule-based mastery update for MVP.

    正確答題會提高掌握度，較高難度題目給較多加分。
    錯誤答題會降低掌握度，避免只靠完成進度虛增分數。
    """
    cfg = config or MasteryUpdateConfig()
    difficulty = max(1, min(5, int(difficulty)))
    if is_correct:
        delta = cfg.correct_gain + (difficulty - 1) * cfg.difficulty_bonus
    else:
        delta = -cfg.incorrect_penalty
    return clamp(current_score + delta, cfg.min_score, cfg.max_score)


def mastery_label(score: float) -> str:
    if score >= 85:
        return "已掌握"
    if score >= 60:
        return "接近掌握"
    if score >= 30:
        return "需要練習"
    return "尚未開始"
