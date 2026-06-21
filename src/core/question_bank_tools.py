from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Dict, Iterable, List

ALLOWED_TYPES = {
    "mcq",
    "concept_check",
    "scenario_debug",
    "code_understanding",
    "code_function",
    "code_bug",
    "data_case",
    "evaluation_trap",
    "compare_methods",
    "choose_pipeline",
    "pipeline_choice",
    "error_message",
    "failure_analysis",
}

TYPE_LABELS = {
    "mcq": "觀念題",
    "concept_check": "觀念辨識",
    "scenario_debug": "實務除錯",
    "code_understanding": "程式碼理解",
    "code_function": "程式碼功能理解",
    "code_bug": "程式碼 Bug 辨識",
    "data_case": "資料情境",
    "evaluation_trap": "評估陷阱",
    "compare_methods": "方法比較",
    "choose_pipeline": "流程選擇",
    "pipeline_choice": "Pipeline 選擇",
    "error_message": "錯誤訊息判讀",
    "failure_analysis": "失敗分析",
}


def normalize_text(text: str) -> str:
    text = (text or "").lower().strip()
    text = re.sub(r"\s+", "", text)
    text = re.sub(r"[，。！？、：；,.!?;:\-—_`'\"()（）\[\]{}]", "", text)
    return text


def text_similarity(a: str, b: str) -> float:
    na = normalize_text(a)
    nb = normalize_text(b)
    if not na and not nb:
        return 1.0
    if not na or not nb:
        return 0.0
    return SequenceMatcher(None, na, nb).ratio()


def find_duplicate_risks(questions: Iterable[Dict], threshold: float = 0.88) -> List[Dict]:
    qlist = list(questions)
    risks: List[Dict] = []
    for i, qa in enumerate(qlist):
        for qb in qlist[i + 1:]:
            if qa.get("question_id") == qb.get("question_id"):
                risks.append({
                    "question_id_a": qa.get("question_id"),
                    "question_id_b": qb.get("question_id"),
                    "similarity": 1.0,
                    "reason": "question_id 重複",
                })
                continue
            # v0.9 題庫使用可重用模板，跨技能的題幹結構可能相似但學習目標不同。
            # 因此只把同一 skill 內的高相似題列為真正重複風險。
            if qa.get("skill_id") != qb.get("skill_id"):
                continue
            sim = text_similarity(qa.get("question") or qa.get("prompt", ""), qb.get("question") or qb.get("prompt", ""))
            if sim >= threshold:
                risks.append({
                    "question_id_a": qa.get("question_id"),
                    "question_id_b": qb.get("question_id"),
                    "similarity": round(sim, 3),
                    "reason": "題幹文字相似度偏高",
                })
    return sorted(risks, key=lambda r: r["similarity"], reverse=True)


def summarize_question_types(questions: Iterable[Dict]) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    for q in questions:
        qtype = q.get("question_type", "unknown")
        counts[qtype] = counts.get(qtype, 0) + 1
    return counts


def practicality_score(question: Dict) -> int:
    text = " ".join(str(question.get(k, "")) for k in ["question", "prompt", "explanation"])
    keywords = [
        "validation", "test", "上線", "production", "pipeline", "資料洩漏", "洩漏", "缺失", "未知類別",
        "bug", "錯誤", "資料分布", "部署", "schema", "重現", "監控", "實務", "程式碼", "code",
    ]
    return sum(1 for k in keywords if k.lower() in text.lower())


def suggest_review_priority(questions: Iterable[Dict]) -> List[Dict]:
    rows = []
    for q in questions:
        rows.append({
            "question_id": q.get("question_id"),
            "skill_id": q.get("skill_id"),
            "question_type": q.get("question_type"),
            "difficulty": q.get("difficulty"),
            "practicality_score": practicality_score(q),
            "question": (q.get("question") or q.get("prompt") or "")[:100],
        })
    return sorted(rows, key=lambda r: (r["difficulty"], r["practicality_score"]), reverse=True)
