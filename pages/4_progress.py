import pandas as pd
import streamlit as st

from src.core.analytics import get_domain_mastery, get_overall_accuracy, get_recent_activity, get_skill_accuracy, get_today_activity, get_weakest_skills
from src.core.code_understanding import load_code_understanding_questions, validate_code_understanding_questions
from src.core.database import get_all_questions, get_user_skill_states
from src.core.question_quality import summarize_question_bank
from src.core.question_bank_tools import find_duplicate_risks, summarize_question_types, suggest_review_priority
from src.core.retention import get_repeat_question_retention, summarize_retention
from src.core.runtime import USER_ID, get_connection

st.set_page_config(page_title="Progress", layout="wide")
st.title("Progress 學習進度")
st.caption("查看子領域掌握度、技能弱點、近七天答題與記憶保留摘要。")

conn = get_connection()
overall = get_overall_accuracy(conn, USER_ID)
today = get_today_activity(conn, USER_ID)
retention_rows = get_repeat_question_retention(conn, USER_ID)
retention_summary = summarize_retention(retention_rows)
skills = get_user_skill_states(conn, USER_ID)

avg_mastery = sum(s["mastery_score"] for s in skills) / max(1, len(skills))
col1, col2, col3, col4 = st.columns(4)
col1.metric("平均掌握度", f"{avg_mastery:.1f}%")
col2.metric("總答題", overall["total"])
col3.metric("總正確率", f"{overall['accuracy'] * 100:.1f}%")
col4.metric("今日答題", today["total"])

st.header("各子領域掌握度")
domain_rows = get_domain_mastery(conn, USER_ID)
st.dataframe(pd.DataFrame(domain_rows), use_container_width=True, hide_index=True)

st.header("各技能狀態")
skill_acc = get_skill_accuracy(conn, USER_ID)
domain_filter = st.selectbox("篩選子領域", ["全部"] + sorted({row.get("domain_name", "General") for row in domain_rows}))
if domain_filter != "全部":
    skill_acc = [row for row in skill_acc if row.get("domain_name") == domain_filter]
st.dataframe(pd.DataFrame(skill_acc), use_container_width=True, hide_index=True)

st.header("最弱技能")
weak = get_weakest_skills(conn, USER_ID, limit=5)
if weak:
    st.dataframe(pd.DataFrame(weak), use_container_width=True, hide_index=True)
else:
    st.info("還沒有足夠紀錄。")

st.header("近七天學習紀錄")
recent = get_recent_activity(conn, USER_ID, days=7)
st.dataframe(pd.DataFrame(recent), use_container_width=True, hide_index=True)

st.header("記憶保留摘要")
st.write("這裡用同一題的重複作答結果粗略估計 retention，不等於正式使用者研究。")
st.json(retention_summary)
if retention_rows:
    st.dataframe(pd.DataFrame(retention_rows), use_container_width=True, hide_index=True)
else:
    st.info("同一題重複作答資料不足，暫時無法估計 retention。")

with st.expander("管理者資訊：題庫品質、重複風險與題型分布"):
    questions = get_all_questions(conn)
    quality = summarize_question_bank(questions)
    st.json(quality)
    st.markdown("**題型分布**")
    st.json(summarize_question_types(questions))
    duplicate_risks = find_duplicate_risks(questions, threshold=0.88)
    if duplicate_risks:
        st.warning(f"發現 {len(duplicate_risks)} 組重複風險題目。")
        st.dataframe(pd.DataFrame(duplicate_risks[:20]), use_container_width=True, hide_index=True)
    else:
        st.success("未發現高風險重複題。")
    st.markdown("**高價值實務題排序**")
    st.dataframe(pd.DataFrame(suggest_review_priority(questions)[:20]), use_container_width=True, hide_index=True)
    code_issues = validate_code_understanding_questions(load_code_understanding_questions())
    if code_issues:
        st.warning("程式碼理解題有格式問題。")
        st.dataframe(pd.DataFrame(code_issues), use_container_width=True, hide_index=True)
    else:
        st.success("程式碼理解題格式檢查通過。")
