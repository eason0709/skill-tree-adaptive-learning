from __future__ import annotations

import ast
from typing import Dict, Iterable, List

from .difficulty import difficulty_gap, estimate_difficulty
from .schema import ALLOWED_QUESTION_TYPES, ValidationIssue, get_required_fields


def _validate_python_snippet(code: str) -> bool:
    try:
        ast.parse(code or "")
        return True
    except SyntaxError:
        return False


def validate_question(question: Dict) -> List[Dict[str, str]]:
    issues: List[ValidationIssue] = []
    qtype = question.get("question_type")

    if qtype not in ALLOWED_QUESTION_TYPES:
        issues.append(ValidationIssue("error", "question_type", f"不支援的題型：{qtype}"))
        return [i.as_dict() for i in issues]

    for field in get_required_fields(qtype):
        value = question.get(field)
        if value is None or value == "" or value == []:
            issues.append(ValidationIssue("error", field, "必要欄位缺失或為空"))

    choices = question.get("choices", [])
    if not isinstance(choices, list) or len(choices) != 4:
        issues.append(ValidationIssue("error", "choices", "choices 必須剛好 4 個"))
    elif len(set(choices)) != 4:
        issues.append(ValidationIssue("error", "choices", "choices 不可重複"))

    if question.get("answer") not in choices:
        issues.append(ValidationIssue("error", "answer", "answer 必須存在於 choices"))

    try:
        difficulty = int(question.get("difficulty", 0))
        if difficulty < 1 or difficulty > 5:
            issues.append(ValidationIssue("error", "difficulty", "difficulty 必須介於 1 到 5"))
    except (TypeError, ValueError):
        issues.append(ValidationIssue("error", "difficulty", "difficulty 必須是整數"))

    explanation = question.get("explanation", "")
    if len(explanation) < 30:
        issues.append(ValidationIssue("warning", "explanation", "解釋偏短，可能不足以支援學習"))

    answer = question.get("answer", "")
    if choices and isinstance(choices, list):
        avg_other_len = sum(len(c) for c in choices if c != answer) / max(1, len([c for c in choices if c != answer]))
        if avg_other_len > 0 and len(answer) > avg_other_len * 1.8:
            issues.append(ValidationIssue("warning", "answer", "正解長度明顯長於其他選項，可能太容易猜"))

    if qtype in {"code_function", "code_bug"} and question.get("code"):
        if not _validate_python_snippet(question["code"]):
            issues.append(ValidationIssue("error", "code", "code 不是有效 Python 語法"))

    if qtype == "code_bug" and question.get("fixed_code"):
        if not _validate_python_snippet(question["fixed_code"]):
            issues.append(ValidationIssue("warning", "fixed_code", "fixed_code 不是有效 Python 語法"))

    if difficulty_gap(question) >= 2:
        issues.append(ValidationIssue("warning", "difficulty", f"LLM/草稿難度與規則推估差距過大，規則推估為 {estimate_difficulty(question)}"))

    if qtype == "concept_check" and int(question.get("difficulty", 1)) >= 4:
        issues.append(ValidationIssue("warning", "difficulty", "concept_check 不建議標成高難度"))

    return [i.as_dict() for i in issues]


def validate_questions(questions: Iterable[Dict]) -> List[Dict]:
    rows: List[Dict] = []
    for q in questions:
        issues = validate_question(q)
        error_count = sum(1 for i in issues if i["level"] == "error")
        warning_count = sum(1 for i in issues if i["level"] == "warning")
        rows.append({
            "question_id": q.get("question_id"),
            "skill_id": q.get("skill_id"),
            "question_type": q.get("question_type"),
            "difficulty": q.get("difficulty"),
            "estimated_difficulty": estimate_difficulty(q),
            "error_count": error_count,
            "warning_count": warning_count,
            "status": "pass" if error_count == 0 else "reject",
            "issues": issues,
        })
    return rows
