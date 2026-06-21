from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional

from .runtime import ROOT

CODE_QUESTIONS_PATH = ROOT / "data" / "code_understanding_questions.json"


def load_code_understanding_questions(path: Path | str = CODE_QUESTIONS_PATH) -> List[Dict]:
    path = Path(path)
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_code_question(question_id: str, path: Path | str = CODE_QUESTIONS_PATH) -> Optional[Dict]:
    for question in load_code_understanding_questions(path):
        if question.get("question_id") == question_id:
            return question
    return None


def get_code_questions_by_skill(skill_id: str | None = None, min_difficulty: int = 1) -> List[Dict]:
    questions = load_code_understanding_questions()
    result = []
    for q in questions:
        if skill_id and q.get("skill_id") != skill_id:
            continue
        if int(q.get("difficulty", 1)) < int(min_difficulty):
            continue
        result.append(q)
    return sorted(result, key=lambda q: (-int(q.get("difficulty", 1)), q.get("question_id", "")))


def validate_code_understanding_questions(questions: List[Dict]) -> List[Dict]:
    required = ["question_id", "skill_id", "prompt", "code", "choices", "answer", "explanation"]
    issues = []
    seen = set()
    for q in questions:
        qid = q.get("question_id", "<missing>")
        if qid in seen:
            issues.append({"question_id": qid, "issue": "duplicate_id", "message": "question_id 重複。"})
        seen.add(qid)
        for key in required:
            if key not in q or q.get(key) in (None, "", []):
                issues.append({"question_id": qid, "issue": "missing_field", "message": f"缺少欄位：{key}"})
        choices = q.get("choices", [])
        if isinstance(choices, list) and q.get("answer") not in choices:
            issues.append({"question_id": qid, "issue": "answer_not_in_choices", "message": "正解不在選項中。"})
        if not str(q.get("code", "")).strip():
            issues.append({"question_id": qid, "issue": "empty_code", "message": "程式碼片段為空。"})
    return issues
