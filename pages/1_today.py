import pandas as pd
import streamlit as st

from src.core.analytics import get_domain_mastery
from src.core.learning_flow import build_today_plan
from src.core.runtime import USER_ID, get_connection
from src.core.ui_components import hero, inject_app_css, skill_card, task_card

st.set_page_config(page_title="Today", layout="wide")
inject_app_css()
hero("Today 今日任務", "v0.9 已擴充多子領域題庫。先看今日任務，再依子領域進入 Learn 或 Review。")

conn = get_connection()
plan = build_today_plan(conn, USER_ID)
today = plan["today"]
domain_rows = get_domain_mastery(conn, USER_ID)

col1, col2, col3, col4 = st.columns(4)
with col1: task_card("今日答題", str(today["total"]), "完成越多，統計越穩定")
with col2: task_card("今日答對", str(today["correct"]), "答錯會進錯題回顧")
with col3: task_card("今日正確率", f"{today['accuracy'] * 100:.1f}%", "單日數值只作參考")
with col4: task_card("子領域數", str(len(domain_rows)), "v0.9 擴充後的學習範圍")

st.subheader("子領域掌握度")
if domain_rows:
    st.dataframe(pd.DataFrame(domain_rows), use_container_width=True, hide_index=True)

st.subheader("建議流程")
for step in plan["recommended_steps"]:
    st.write(f"- {step}")

left, right = st.columns([1, 1])
with left:
    st.subheader("今日到期複習")
    if plan["due_skills"]:
        for s in plan["due_skills"][:5]:
            skill_card(s["name"], s["mastery_score"], "到期", f"下次複習：{s.get('next_review') or '未安排'}")
        st.info("到 Review 頁面完成今日複習。")
    else:
        st.success("目前沒有到期複習。")

with right:
    st.subheader("建議學習")
    next_skill = plan["next_skill"]
    if next_skill:
        skill_card(next_skill["name"], next_skill["mastery_score"], "建議", "此技能已解鎖，且掌握度仍偏低。")
    else:
        st.success("目前沒有明確待學技能。")

st.subheader("錯題回顧")
if plan["wrong_retry"]:
    st.write(f"目前有 {len(plan['wrong_retry'])} 題最近錯題可以重練。")
    st.dataframe(pd.DataFrame([
        {"技能": q["skill_name"], "難度": q["difficulty"], "題目": q["question"][:100]}
        for q in plan["wrong_retry"]
    ]), use_container_width=True, hide_index=True)
else:
    st.info("目前沒有錯題紀錄。")
