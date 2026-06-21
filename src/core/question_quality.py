from __future__ import annotations

from typing import Dict, Iterable, List

from .question_utils import answer_position_distribution, difficulty_distribution, validate_questions


def summarize_question_bank(questions: Iterable[Dict]) -> Dict:
    question_list = list(questions)
    issues = validate_questions(question_list)
    answer_positions = answer_position_distribution(question_list)
    difficulties = difficulty_distribution(question_list)

    first_option_ratio = 0.0
    if question_list:
        first_option_ratio = answer_positions.get(0, 0) / len(question_list)

    return {
        "total_questions": len(question_list),
        "issues": [issue.__dict__ for issue in issues],
        "issue_count": len(issues),
        "answer_position_distribution": answer_positions,
        "difficulty_distribution": difficulties,
        "first_option_ratio": first_option_ratio,
    }


def practical_question_ratio(questions: Iterable[Dict]) -> float:
    question_list = list(questions)
    if not question_list:
        return 0.0
    practical_keywords = ["實務", "專案", "資料", "程式", "部署", "錯誤", "pipeline", "production", "validation"]
    count = sum(1 for q in question_list if any(k in q.get("question", "") for k in practical_keywords))
    return count / len(question_list)
