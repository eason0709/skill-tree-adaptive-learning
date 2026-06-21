import pandas as pd
import streamlit as st

from src.core.analytics import get_overall_accuracy, get_today_activity
from src.core.learning_flow import build_today_plan, summarize_navigation
from src.core.runtime import USER_ID, get_connection
from src.core.ui_components import hero, inject_app_css, task_card

st.set_page_config(page_title="Skill Tree Learning", layout="wide")
inject_app_css()
hero("Skill Tree Learning v1.0", "GitHub Release Candidate：多子領域自適應學習系統，包含技能樹、掌握度追蹤、題目工廠與題庫審查工具。")

conn = get_connection()
plan = build_today_plan(conn, USER_ID)
overall = get_overall_accuracy(conn, USER_ID)
today = get_today_activity(conn, USER_ID)

col1, col2, col3, col4 = st.columns(4)
with col1: task_card("今日答題", str(today["total"]), "今天已完成的題數")
with col2: task_card("總答題", str(overall["total"]), "累積作答紀錄")
with col3: task_card("總正確率", f"{overall['accuracy'] * 100:.1f}%", "用來粗略觀察學習狀態")
with col4:
    next_name = plan["next_skill"]["name"] if plan["next_skill"] else "暫無"
    task_card("下一個技能", next_name, "系統根據掌握度與解鎖狀態推薦")

st.subheader("建議使用流程")
st.dataframe(pd.DataFrame(summarize_navigation()), use_container_width=True, hide_index=True)

st.subheader("目前摘要")
left, mid, right = st.columns(3)
with left:
    st.info(f"到期複習技能：{len(plan['due_skills'])} 個")
with mid:
    st.info(f"可回顧錯題：{len(plan['wrong_retry'])} 題")
with right:
    if plan["next_skill"]:
        st.info(f"建議學習：{plan['next_skill']['name']} ({plan['next_skill']['mastery_score']:.1f}%)")
    else:
        st.info("目前沒有明確待學技能")

st.markdown(
    """
### v1.0 更新

- 擴充 6 個子領域：Python、Pandas、統計、資料前處理、模型評估、ML 上線維護。
- 擴充 38 個技能節點與 342 題正式題庫。
- Learn 頁加入子領域篩選，避免使用者面對過長技能清單。
- Progress 頁加入子領域掌握度。
- Question Factory 保留生成、驗證、去重、覆蓋率分析與匯入流程。
"""
)
