from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Iterable, List

from .schema import normalize_question_for_db
from .validator import validate_question


def load_questions(path: Path | str) -> List[Dict]:
    path = Path(path)
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def save_questions(path: Path | str, questions: Iterable[Dict]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(list(questions), ensure_ascii=False, indent=2), encoding="utf-8")


def import_validated_questions(candidate_questions: Iterable[Dict], official_bank_path: Path | str) -> Dict:
    """Append valid generated questions to the official JSON bank.

    Only error-free questions are imported. Warnings are allowed because they can
    be reviewed later, but invalid schema is rejected.
    """
    official = load_questions(official_bank_path)
    existing_ids = {q.get("question_id") for q in official}
    imported: List[Dict] = []
    rejected: List[Dict] = []

    for q in candidate_questions:
        issues = validate_question(q)
        has_error = any(i["level"] == "error" for i in issues)
        if has_error or q.get("question_id") in existing_ids:
            rejected.append({"question_id": q.get("question_id"), "issues": issues or [{"level": "error", "field": "question_id", "message": "question_id 已存在"}]})
            continue
        normalized = normalize_question_for_db(q)
        official.append(normalized)
        existing_ids.add(normalized["question_id"])
        imported.append(normalized)

    save_questions(official_bank_path, official)
    return {"imported_count": len(imported), "rejected_count": len(rejected), "imported": imported, "rejected": rejected}
