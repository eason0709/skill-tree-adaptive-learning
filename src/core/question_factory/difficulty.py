from __future__ import annotations

from typing import Dict


def estimate_difficulty(question: Dict) -> int:
    """Estimate difficulty using transparent rules.

    LLM-provided difficulty is treated as a hint, not ground truth.
    """
    qtype = question.get("question_type", "concept_check")
    text = " ".join(str(question.get(k, "")) for k in ["question", "context", "code", "explanation"])
    text_l = text.lower()

    if qtype == "concept_check":
        return min(int(question.get("difficulty", 2)), 2)
    if qtype == "code_function":
        return 3
    if qtype in {"code_bug", "error_message"}:
        base = 4
    elif qtype in {"data_case", "evaluation_trap"}:
        base = 4
    elif qtype == "pipeline_choice":
        base = 5
    else:
        base = int(question.get("difficulty", 3))

    hard_terms = ["data leakage", "資料洩漏", "validation", "deployment", "上線", "schema", "time", "未來", "drift", "pipeline"]
    if sum(1 for term in hard_terms if term in text_l) >= 3:
        base = max(base, 5)
    return max(1, min(5, base))


def difficulty_gap(question: Dict) -> int:
    return abs(int(question.get("difficulty", 3)) - estimate_difficulty(question))
