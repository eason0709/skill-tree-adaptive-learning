from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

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

REQUIRED_FIELDS = ["question_id", "skill_id", "question_type", "difficulty", "choices", "answer", "explanation"]
CODE_LIKE_TYPES = {"code_understanding", "code_function", "code_bug"}


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def normalize(text: str) -> str:
    text = (text or "").lower().strip()
    text = re.sub(r"\s+", "", text)
    text = re.sub(r"[，。！？、：；,.!?;:\-—_`'\"()（）\[\]{}]", "", text)
    return text


def sim(a: str, b: str) -> float:
    na, nb = normalize(a), normalize(b)
    if not na and not nb:
        return 1.0
    if not na or not nb:
        return 0.0
    return SequenceMatcher(None, na, nb).ratio()


def q_text(q: Dict[str, Any]) -> str:
    return " ".join(str(q.get(k, "")) for k in ["context", "question", "prompt", "error_message", "code", "answer"])


def has_code_content(q: Dict[str, Any]) -> bool:
    if q.get("code"):
        return True
    text = str(q.get("question", "")) + "\n" + str(q.get("prompt", ""))
    code_markers = ["以下程式碼", "```", "import ", " = ", ".fit", ".transform", ".merge", "groupby", "train_test_split", "print("]
    return any(marker in text for marker in code_markers)


def validate_questions(questions: List[Dict[str, Any]], skills: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    errors: List[Dict[str, Any]] = []
    seen_ids: set[str] = set()
    for idx, q in enumerate(questions):
        qid = str(q.get("question_id", f"row_{idx}"))
        for field in REQUIRED_FIELDS:
            if field not in q or q.get(field) in (None, ""):
                errors.append({"question_id": qid, "error": f"缺少必要欄位: {field}"})
        if qid in seen_ids:
            errors.append({"question_id": qid, "error": "question_id 重複"})
        seen_ids.add(qid)
        if q.get("skill_id") not in skills:
            errors.append({"question_id": qid, "error": "skill_id 不存在於 skills_ml.json"})
        if q.get("question_type") not in ALLOWED_TYPES:
            errors.append({"question_id": qid, "error": "question_type 不在允許清單"})
        try:
            difficulty = int(q.get("difficulty"))
            if difficulty < 1 or difficulty > 5:
                errors.append({"question_id": qid, "error": "difficulty 不在 1 到 5"})
        except Exception:
            errors.append({"question_id": qid, "error": "difficulty 不是整數"})
        choices = q.get("choices")
        if not isinstance(choices, list) or len(choices) != 4:
            errors.append({"question_id": qid, "error": "choices 必須剛好 4 個"})
        elif q.get("answer") not in choices:
            errors.append({"question_id": qid, "error": "answer 不在 choices 內"})
        if q.get("question_type") in CODE_LIKE_TYPES and not has_code_content(q):
            errors.append({"question_id": qid, "error": "程式碼題缺少 code 內容"})
        if not str(q.get("explanation", "")).strip() or len(str(q.get("explanation", ""))) < 20:
            errors.append({"question_id": qid, "error": "explanation 過短"})
    return errors


def find_duplicate_risks(questions: List[Dict[str, Any]], threshold: float = 0.88) -> List[Dict[str, Any]]:
    risks: List[Dict[str, Any]] = []
    for i, qa in enumerate(questions):
        for qb in questions[i + 1 :]:
            if qa.get("skill_id") != qb.get("skill_id"):
                continue
            score = sim(q_text(qa), q_text(qb))
            if score >= threshold:
                risks.append(
                    {
                        "question_id_a": qa.get("question_id"),
                        "question_id_b": qb.get("question_id"),
                        "skill_id": qa.get("skill_id"),
                        "similarity": round(score, 3),
                        "question_a": (qa.get("question") or qa.get("prompt") or "")[:120],
                        "question_b": (qb.get("question") or qb.get("prompt") or "")[:120],
                    }
                )
    return sorted(risks, key=lambda x: x["similarity"], reverse=True)


def answer_position_counts(questions: Iterable[Dict[str, Any]]) -> Counter:
    counts: Counter = Counter()
    labels = ["A", "B", "C", "D"]
    for q in questions:
        choices = q.get("choices", [])
        if isinstance(choices, list) and q.get("answer") in choices:
            counts[labels[choices.index(q.get("answer"))]] += 1
    return counts


def make_sample_rows(questions: List[Dict[str, Any]], skills: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    groups: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for q in questions:
        skill = skills.get(q.get("skill_id"), {})
        domain = skill.get("domain_name", "未分類")
        key = (domain, q.get("question_type", "unknown"))
        if key not in groups:
            groups[key] = q
    rows = []
    for (domain, qtype), q in sorted(groups.items()):
        rows.append(
            {
                "domain_name": domain,
                "skill_id": q.get("skill_id"),
                "question_type": qtype,
                "difficulty": q.get("difficulty"),
                "question_id": q.get("question_id"),
                "question": q.get("question") or q.get("prompt") or "",
                "answer": q.get("answer", ""),
                "explanation": q.get("explanation", ""),
            }
        )
    return rows


def write_csv(path: Path, rows: List[Dict[str, Any]], fieldnames: List[str] | None = None) -> None:
    cols = fieldnames or (list(rows[0].keys()) if rows else [])
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        if not cols:
            return
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        writer.writerows(rows)


def md_table(counter: Counter) -> str:
    if not counter:
        return "無資料\n"
    lines = ["| 項目 | 數量 |", "|---|---:|"]
    for key, count in sorted(counter.items(), key=lambda x: str(x[0])):
        lines.append(f"| {key} | {count} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit the local question bank and create report files.")
    parser.add_argument("--questions", default="data/question_bank_expanded.json")
    parser.add_argument("--skills", default="data/skills_ml.json")
    parser.add_argument("--out-dir", default="reports")
    parser.add_argument("--duplicate-threshold", type=float, default=0.88)
    args = parser.parse_args()

    root = Path.cwd()
    questions_path = root / args.questions
    skills_path = root / args.skills
    out_dir = root / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    questions = load_json(questions_path)
    skills_list = load_json(skills_path)
    skills = {s["skill_id"]: s for s in skills_list}

    errors = validate_questions(questions, skills)
    duplicate_risks = find_duplicate_risks(questions, threshold=args.duplicate_threshold)

    domain_counts: Counter = Counter()
    skill_counts: Counter = Counter()
    for q in questions:
        skill = skills.get(q.get("skill_id"), {})
        domain_counts[skill.get("domain_name", "未分類")] += 1
        skill_counts[q.get("skill_id", "unknown")] += 1

    type_counts = Counter(q.get("question_type", "unknown") for q in questions)
    difficulty_counts = Counter(str(q.get("difficulty", "unknown")) for q in questions)
    position_counts = answer_position_counts(questions)

    summary_rows = [
        {"metric": "total_questions", "value": len(questions)},
        {"metric": "total_skills", "value": len(skills)},
        {"metric": "total_domains", "value": len(set(s.get("domain_id") for s in skills_list))},
        {"metric": "question_types", "value": len(type_counts)},
        {"metric": "validation_errors", "value": len(errors)},
        {"metric": "duplicate_risks", "value": len(duplicate_risks)},
    ]
    write_csv(out_dir / "question_audit_summary.csv", summary_rows, ["metric", "value"])
    write_csv(out_dir / "question_validation_errors.csv", errors, ["question_id", "error"])
    write_csv(out_dir / "question_duplicate_risks.csv", duplicate_risks, ["question_id_a", "question_id_b", "skill_id", "similarity", "question_a", "question_b"])
    sample_rows = make_sample_rows(questions, skills)
    write_csv(out_dir / "question_sample_review.csv", sample_rows)

    report = []
    report.append("# 題庫審查報告\n")
    report.append("本報告由 `scripts/audit_question_bank.py` 自動產生，用於確認題庫分布、格式錯誤、重複風險與人工抽樣審查範圍。\n")
    report.append("## 摘要\n")
    report.append(f"- 題目總數：{len(questions)}\n")
    report.append(f"- 技能節點：{len(skills)}\n")
    report.append(f"- 子領域數：{len(set(s.get('domain_id') for s in skills_list))}\n")
    report.append(f"- 題型數：{len(type_counts)}\n")
    report.append(f"- 格式錯誤：{len(errors)}\n")
    report.append(f"- 高相似重複風險：{len(duplicate_risks)}\n")
    report.append("\n## 子領域分布\n")
    report.append(md_table(domain_counts))
    report.append("\n## 題型分布\n")
    report.append(md_table(type_counts))
    report.append("\n## 難度分布\n")
    report.append(md_table(difficulty_counts))
    report.append("\n## 正解位置分布\n")
    report.append(md_table(position_counts))
    report.append("\n## 技能題數分布\n")
    report.append(md_table(skill_counts))
    report.append("\n## 審查檔案\n")
    report.append("- `reports/question_audit_summary.csv`：摘要指標\n")
    report.append("- `reports/question_validation_errors.csv`：格式錯誤清單\n")
    report.append("- `reports/question_duplicate_risks.csv`：高相似題清單\n")
    report.append("- `reports/question_sample_review.csv`：每個子領域與題型抽樣 1 題，供人工檢查內容品質\n")
    report.append("\n## 人工抽樣審查建議\n")
    report.append("建議先檢查 `question_sample_review.csv`。它會從每個 `domain_name × question_type` 組合抽 1 題，因此不用逐題檢查完整題庫。\n")
    (out_dir / "question_audit_report.md").write_text("".join(report), encoding="utf-8")

    print(f"Wrote audit report to {out_dir / 'question_audit_report.md'}")
    print(f"Questions: {len(questions)}, validation errors: {len(errors)}, duplicate risks: {len(duplicate_risks)}")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
