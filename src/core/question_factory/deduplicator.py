from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Dict, Iterable, List, Tuple


def normalize_text(text: str) -> str:
    text = (text or "").lower().strip()
    text = re.sub(r"\s+", "", text)
    text = re.sub(r"[，。！？、：；,.!?;:\-—_`'\"()（）\[\]{}]", "", text)
    return text


def similarity(a: str, b: str) -> float:
    na, nb = normalize_text(a), normalize_text(b)
    if not na and not nb:
        return 1.0
    if not na or not nb:
        return 0.0
    return SequenceMatcher(None, na, nb).ratio()


def question_text(question: Dict) -> str:
    return " ".join(str(question.get(k, "")) for k in ["question", "context", "error_message", "code", "answer"])


def duplicate_key(question: Dict) -> Tuple[str, str, str, str, str]:
    meta = question.get("generation_meta", {}) or {}
    return (
        str(question.get("skill_id", "")),
        str(question.get("question_type", "")),
        str(meta.get("source_id", "")),
        str(meta.get("bug_pattern", "")),
        normalize_text(question_text(question)),
    )


def find_duplicate_risks(candidates: Iterable[Dict], existing: Iterable[Dict] | None = None, threshold: float = 0.74) -> List[Dict]:
    pool = [("candidate", q) for q in candidates]
    if existing:
        pool += [("existing", q) for q in existing]

    risks: List[Dict] = []
    for i, (kind_a, qa) in enumerate(pool):
        for kind_b, qb in pool[i + 1:]:
            if kind_a == "existing" and kind_b == "existing":
                continue
            if qa.get("question_id") == qb.get("question_id"):
                risks.append({
                    "question_id_a": qa.get("question_id"),
                    "question_id_b": qb.get("question_id"),
                    "similarity": 1.0,
                    "reason": "question_id 重複",
                    "risk_type": "duplicate_id",
                })
                continue
            same_scope = qa.get("skill_id") == qb.get("skill_id") or qa.get("question_type") == qb.get("question_type")
            if not same_scope:
                continue
            score = similarity(question_text(qa), question_text(qb))
            if score >= threshold:
                risks.append({
                    "question_id_a": qa.get("question_id"),
                    "question_id_b": qb.get("question_id"),
                    "similarity": round(score, 3),
                    "reason": "題目與既有題庫或候選題相似度偏高",
                    "risk_type": "text_similarity",
                })
    return sorted(risks, key=lambda r: r["similarity"], reverse=True)


def split_unique_candidates(candidates: Iterable[Dict], existing: Iterable[Dict] | None = None, threshold: float = 0.88) -> Dict[str, List[Dict]]:
    """Split a batch into accepted and duplicate-rejected candidates.

    This is stricter than the display-only duplicate report. The first question
    in a group is kept; later candidates with the same normalized text or high
    similarity to accepted/existing questions are rejected with a reason.
    """
    existing_questions = list(existing or [])
    accepted: List[Dict] = []
    rejected: List[Dict] = []

    for candidate in candidates:
        cand_text = question_text(candidate)
        duplicate_reason = ""
        duplicate_of = ""
        duplicate_score = 0.0

        for pool_question in existing_questions + accepted:
            if candidate.get("question_id") == pool_question.get("question_id"):
                duplicate_reason = "question_id 已存在"
                duplicate_of = str(pool_question.get("question_id", ""))
                duplicate_score = 1.0
                break
            same_scope = candidate.get("skill_id") == pool_question.get("skill_id") or candidate.get("question_type") == pool_question.get("question_type")
            if not same_scope:
                continue
            score = similarity(cand_text, question_text(pool_question))
            if score >= threshold:
                duplicate_reason = "與既有題或本批較早候選題高度相似"
                duplicate_of = str(pool_question.get("question_id", ""))
                duplicate_score = round(score, 3)
                break

        if duplicate_reason:
            rejected_item = dict(candidate)
            rejected_item["rejection_reason"] = duplicate_reason
            rejected_item["duplicate_of"] = duplicate_of
            rejected_item["duplicate_score"] = duplicate_score
            rejected.append(rejected_item)
        else:
            accepted.append(candidate)

    return {"accepted": accepted, "rejected": rejected}
