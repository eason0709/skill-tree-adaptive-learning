from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

ALLOWED_QUESTION_TYPES = {
    "concept_check",
    "code_function",
    "code_bug",
    "data_case",
    "evaluation_trap",
    "pipeline_choice",
    "error_message",
}

BASE_REQUIRED_FIELDS = [
    "question_id",
    "skill_id",
    "question_type",
    "difficulty",
    "question",
    "choices",
    "answer",
    "explanation",
]

TYPE_REQUIRED_FIELDS = {
    "concept_check": BASE_REQUIRED_FIELDS + ["tags"],
    "code_function": BASE_REQUIRED_FIELDS + ["context", "code", "tags"],
    "code_bug": BASE_REQUIRED_FIELDS + ["context", "code", "fixed_code", "tags"],
    "data_case": BASE_REQUIRED_FIELDS + ["context", "tags"],
    "evaluation_trap": BASE_REQUIRED_FIELDS + ["context", "tags"],
    "pipeline_choice": BASE_REQUIRED_FIELDS + ["context", "tags"],
    "error_message": BASE_REQUIRED_FIELDS + ["context", "error_message", "tags"],
}

TYPE_LABELS = {
    "concept_check": "概念辨識",
    "code_function": "程式碼功能理解",
    "code_bug": "程式碼 Bug 辨識",
    "data_case": "資料處理情境",
    "evaluation_trap": "模型評估陷阱",
    "pipeline_choice": "Pipeline 選擇",
    "error_message": "錯誤訊息判讀",
}


@dataclass(frozen=True)
class ValidationIssue:
    level: str
    field: str
    message: str

    def as_dict(self) -> Dict[str, str]:
        return {"level": self.level, "field": self.field, "message": self.message}


def get_required_fields(question_type: str) -> List[str]:
    return TYPE_REQUIRED_FIELDS.get(question_type, BASE_REQUIRED_FIELDS)


def normalize_question_for_db(question: Dict[str, Any]) -> Dict[str, Any]:
    """Flatten rich generated questions into the current DB question format.

    The current app stores only question/choices/answer/explanation in SQLite.
    To avoid a migration, context/code/error messages are folded into the question
    text. The richer fields remain available in JSON exports.
    """
    parts: List[str] = []
    if question.get("context"):
        parts.append(f"情境：{question['context']}")
    if question.get("error_message"):
        parts.append(f"錯誤訊息：\n{question['error_message']}")
    if question.get("code"):
        parts.append(f"程式碼：\n{question['code']}")
    parts.append(question.get("question", ""))

    explanation = question.get("explanation", "")
    if question.get("fixed_code"):
        explanation = f"{explanation}\n\n修正版程式碼：\n{question['fixed_code']}"

    return {
        "question_id": question["question_id"],
        "skill_id": question["skill_id"],
        "question_type": question.get("question_type", "concept_check"),
        "difficulty": int(question.get("difficulty", 3)),
        "question": "\n\n".join(p for p in parts if p).strip(),
        "choices": list(question.get("choices", [])),
        "answer": question.get("answer", ""),
        "explanation": explanation,
    }
