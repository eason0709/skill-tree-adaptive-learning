from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from src.core.database import get_all_questions
from src.core.question_factory.coverage import build_coverage_report
from src.core.question_factory.deduplicator import find_duplicate_risks, split_unique_candidates
from src.core.question_factory.generator import build_generation_prompt, generate_drafts, load_json
from src.core.question_factory.importer import import_validated_questions, save_questions
from src.core.question_factory.validator import validate_questions
from src.core.runtime import QUESTIONS_PATH, ROOT, get_connection
from src.core.ui_components import hero, inject_app_css

st.set_page_config(page_title="Question Factory", layout="wide")
inject_app_css()
hero("Question Factory 題目工廠", "用技能規格、題型模板與來源材料產生候選題，再經過格式驗證、去重、覆蓋率檢查後才匯入正式題庫。")

FACTORY_ROOT = ROOT / "question_factory"
SKILL_DIR = FACTORY_ROOT / "skill_specs"
TEMPLATE_DIR = FACTORY_ROOT / "question_type_templates"
SOURCE_DIR = FACTORY_ROOT / "source_materials"
DRAFT_PATH = FACTORY_ROOT / "generated_drafts" / "latest_drafts.json"
VALIDATED_PATH = FACTORY_ROOT / "validated_questions" / "latest_validated.json"
REJECTED_PATH = FACTORY_ROOT / "rejected_questions" / "latest_rejected.json"
REPORT_PATH = FACTORY_ROOT / "reports" / "latest_coverage_report.json"

conn = get_connection()
existing_questions = get_all_questions(conn)

skill_files = sorted(SKILL_DIR.glob("*.json"))
template_files = sorted(TEMPLATE_DIR.glob("*.json"))
source_files = sorted(SOURCE_DIR.glob("*.json"))

if not skill_files or not template_files or not source_files:
    st.error("Question Factory 規格資料不完整。請檢查 question_factory/ 目錄。")
    st.stop()

st.info("目前此頁使用本機 template-based generator，不需要 API key。日後可把同一套 prompt 接到 LLM API，但仍必須經過驗證與匯入流程。")

col_a, col_b, col_c = st.columns(3)
with col_a:
    skill_path = st.selectbox("技能規格", skill_files, format_func=lambda p: p.stem)
with col_b:
    template_path = st.selectbox("題型模板", template_files, format_func=lambda p: p.stem)
with col_c:
    source_path = st.selectbox("來源材料", source_files, format_func=lambda p: p.stem)

skill_spec_bundle = load_json(skill_path)
question_template = load_json(template_path)
source_materials = load_json(source_path)

if "skills" in skill_spec_bundle:
    skill_options = {f"{item['name']} ({item['skill_id']})": item for item in skill_spec_bundle["skills"]}
    selected_skill_label = st.selectbox("選擇技能節點", list(skill_options.keys()))
    skill_spec = {**skill_options[selected_skill_label], "domain_id": skill_spec_bundle.get("domain_id"), "domain_name": skill_spec_bundle.get("domain_name")}
else:
    skill_spec = skill_spec_bundle

col_d, col_e = st.columns(2)
with col_d:
    difficulty = st.slider("目標難度", 1, 5, int(question_template.get("default_difficulty", 4)))
with col_e:
    count = st.slider("產生題數", 1, 20, 6)

with st.expander("查看 LLM Prompt 草稿", expanded=False):
    prompt = build_generation_prompt(skill_spec, question_template, source_materials[0], difficulty)
    st.code(prompt, language="text")

if st.button("產生候選題", type="primary"):
    drafts = generate_drafts(skill_spec, question_template, source_materials, difficulty=difficulty, count=count)
    save_questions(DRAFT_PATH, drafts)
    st.session_state["factory_drafts"] = drafts
    st.success(f"已產生 {len(drafts)} 題候選題，並儲存到 {DRAFT_PATH.relative_to(ROOT)}")

if DRAFT_PATH.exists() and "factory_drafts" not in st.session_state:
    st.session_state["factory_drafts"] = json.loads(DRAFT_PATH.read_text(encoding="utf-8"))

drafts = st.session_state.get("factory_drafts", [])

if drafts:
    st.markdown("## 候選題預覽")
    preview_rows = [
        {
            "question_id": q.get("question_id"),
            "skill_id": q.get("skill_id"),
            "question_type": q.get("question_type"),
            "difficulty": q.get("difficulty"),
            "question": q.get("question"),
        }
        for q in drafts
    ]
    st.dataframe(pd.DataFrame(preview_rows), use_container_width=True, hide_index=True)

    st.markdown("## 驗證結果")
    validation_rows = validate_questions(drafts)
    st.dataframe(pd.DataFrame([{k: v for k, v in row.items() if k != "issues"} for row in validation_rows]), use_container_width=True, hide_index=True)

    with st.expander("詳細問題清單", expanded=False):
        st.json(validation_rows)

    duplicate_risks = find_duplicate_risks(drafts, existing_questions)
    st.markdown("## 重複風險")
    if duplicate_risks:
        st.warning(f"發現 {len(duplicate_risks)} 個重複或高相似風險。")
        st.dataframe(pd.DataFrame(duplicate_risks), use_container_width=True, hide_index=True)
    else:
        st.success("未發現高相似風險。")

    passed_ids = {row["question_id"] for row in validation_rows if row["status"] == "pass"}
    passed_drafts = [q for q in drafts if q.get("question_id") in passed_ids]
    split_result = split_unique_candidates(passed_drafts, existing_questions, threshold=0.88)
    validated = split_result["accepted"]
    duplicate_rejected = split_result["rejected"]
    failed_validation = [q for q in drafts if q.get("question_id") not in passed_ids]
    rejected = duplicate_rejected + failed_validation
    save_questions(VALIDATED_PATH, validated)
    save_questions(REJECTED_PATH, rejected)

    st.markdown("## 本批可匯入狀態")
    col_ok, col_dup, col_fail = st.columns(3)
    col_ok.metric("可匯入候選題", len(validated))
    col_dup.metric("重複拒絕", len(duplicate_rejected))
    col_fail.metric("格式拒絕", len(failed_validation))

    if duplicate_rejected:
        with st.expander("查看重複拒絕原因", expanded=False):
            st.dataframe(pd.DataFrame([
                {
                    "question_id": q.get("question_id"),
                    "duplicate_of": q.get("duplicate_of"),
                    "duplicate_score": q.get("duplicate_score"),
                    "reason": q.get("rejection_reason"),
                    "source_id": (q.get("generation_meta") or {}).get("source_id"),
                    "variant_id": (q.get("generation_meta") or {}).get("variant_id"),
                }
                for q in duplicate_rejected
            ]), use_container_width=True, hide_index=True)

    st.markdown("## 覆蓋率報告")
    coverage_report = build_coverage_report(existing_questions + validated)
    REPORT_PATH.write_text(json.dumps(coverage_report, ensure_ascii=False, indent=2), encoding="utf-8")
    st.json(coverage_report)

    st.markdown("## 匯入正式題庫")
    st.caption("只匯入通過格式驗證且通過 batch 去重的候選題。匯入後請重新執行 `python -m src.core.seed` 或重啟 App。")
    if st.button("匯入通過題目到正式題庫"):
        result = import_validated_questions(validated, QUESTIONS_PATH)
        st.success(f"匯入 {result['imported_count']} 題，拒絕 {result['rejected_count']} 題。")
        st.json(result)
else:
    st.info("尚未產生候選題。")
