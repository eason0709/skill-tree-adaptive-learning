from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence


@dataclass(frozen=True)
class QuestionQualityIssue:
    question_id: str
    issue_type: str
    message: str


def shuffle_choices(question_id: str, choices: Sequence[str], nonce: int | str | None = None) -> List[str]:
    """Return a stable shuffled copy of choices for one question attempt.

    The database stores the correct answer as text. The UI can therefore shuffle the
    displayed choices without changing grading logic. A nonce makes repeated attempts
    on the same question use different option orders.
    """
    shuffled = list(choices)
    seed = f"{question_id}:{nonce if nonce is not None else 'default'}"
    rng = random.Random(seed)
    rng.shuffle(shuffled)
    return shuffled


def get_answer_index(question: Dict) -> int:
    try:
        return list(question["choices"]).index(question["answer"])
    except ValueError:
        return -1


def validate_questions(questions: Iterable[Dict]) -> List[QuestionQualityIssue]:
    issues: List[QuestionQualityIssue] = []
    seen_ids = set()

    for q in questions:
        qid = q.get("question_id", "<missing>")
        choices = q.get("choices", [])
        answer = q.get("answer")
        question_text = q.get("question", "")
        difficulty = q.get("difficulty")

        if qid in seen_ids:
            issues.append(QuestionQualityIssue(qid, "duplicate_id", "question_id 重複。"))
        seen_ids.add(qid)

        if not isinstance(choices, list) or len(choices) < 2:
            issues.append(QuestionQualityIssue(qid, "invalid_choices", "選項數量不足。"))
        elif len(set(choices)) != len(choices):
            issues.append(QuestionQualityIssue(qid, "duplicate_choices", "選項內容重複。"))

        if answer not in choices:
            issues.append(QuestionQualityIssue(qid, "answer_not_in_choices", "正確答案不在選項內。"))

        if not isinstance(difficulty, int) or difficulty < 1 or difficulty > 5:
            issues.append(QuestionQualityIssue(qid, "invalid_difficulty", "difficulty 應該是 1 到 5 的整數。"))

        if isinstance(question_text, str) and len(question_text.strip()) < 12:
            issues.append(QuestionQualityIssue(qid, "too_short", "題目文字過短，可能無法測出實務理解。"))

    return issues


def answer_position_distribution(questions: Iterable[Dict]) -> Dict[int, int]:
    distribution: Dict[int, int] = {}
    for q in questions:
        idx = get_answer_index(q)
        distribution[idx] = distribution.get(idx, 0) + 1
    return distribution


def difficulty_distribution(questions: Iterable[Dict]) -> Dict[int, int]:
    distribution: Dict[int, int] = {}
    for q in questions:
        difficulty = int(q.get("difficulty", 0))
        distribution[difficulty] = distribution.get(difficulty, 0) + 1
    return distribution


def select_question(
    questions: Sequence[Dict],
    target_difficulty: Optional[int] = None,
    exclude_question_ids: Optional[set[str]] = None,
    prefer_practical: bool = False,
) -> Dict:
    """Select a question with optional difficulty and practical-scenario preference."""
    if not questions:
        raise ValueError("No questions available.")

    exclude_question_ids = exclude_question_ids or set()
    candidates = [q for q in questions if q["question_id"] not in exclude_question_ids]
    if not candidates:
        candidates = list(questions)

    if target_difficulty is not None:
        target_difficulty = max(1, min(5, int(target_difficulty)))
        same_or_harder = [q for q in candidates if int(q["difficulty"]) >= target_difficulty]
        if same_or_harder:
            candidates = same_or_harder

    if prefer_practical:
        practical = [
            q
            for q in candidates
            if any(keyword in q["question"] for keyword in ["實務", "專案", "資料", "程式", "部署", "錯誤", "pipeline", "validation", "production"])
        ]
        if practical:
            candidates = practical

    weights = [max(1, int(q.get("difficulty", 1))) for q in candidates]
    return random.choices(list(candidates), weights=weights, k=1)[0]
