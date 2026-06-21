import random

import pandas as pd
import streamlit as st

from src.core.database import get_question, get_questions_for_skill
from src.core.learning_flow import build_today_plan
from src.core.progress import submit_answer
from src.core.question_utils import select_question
from src.core.runtime import USER_ID, get_connection
from src.core.ui_helpers import render_answer_feedback, render_question_block
from src.core.wrong_book import get_questions_to_retry, get_wrong_answer_summary, get_wrong_answers

st.set_page_config(page_title="Review", layout="wide")
st.title("Review 複習")
st.caption("處理今日到期複習與錯題回顧。答錯後會顯示正解與解釋。")

conn = get_connection()
mode = st.radio("複習模式", ["今日複習", "錯題回顧", "錯題列表"], horizontal=True)

if mode == "今日複習":
    plan = build_today_plan(conn, USER_ID)
    due_skills = plan["due_skills"]
    if not due_skills:
        st.success("目前沒有到期複習。可以到 Learn 練新技能。")
        st.stop()
    skill = due_skills[0]
    st.write(f"目前優先複習：**{skill['name']}**，掌握度 {skill['mastery_score']:.1f}%")
    questions = get_questions_for_skill(conn, skill["skill_id"])
    if st.button("抽一題今日複習") or "review_due_qid" not in st.session_state:
        q = select_question(questions, target_difficulty=2, prefer_practical=True)
        st.session_state["review_due_qid"] = q["question_id"]
        st.session_state["review_due_feedback"] = None
        st.session_state["review_due_nonce"] = random.randint(1,999999)
    q = get_question(conn, st.session_state["review_due_qid"])
    selected = render_question_block(q, "review_due", show_code=False)
    if st.button("送出", key="submit_review_due"):
        result = submit_answer(conn, USER_ID, q["question_id"], selected)
        st.session_state["review_due_feedback"] = result
    if st.session_state.get("review_due_feedback"):
        render_answer_feedback(st.session_state["review_due_feedback"], q)

elif mode == "錯題回顧":
    retry_questions = get_questions_to_retry(conn, USER_ID, limit=20)
    if not retry_questions:
        st.info("目前沒有錯題可以回顧。")
        st.stop()
    if st.button("抽一題錯題") or "wrong_retry_qid" not in st.session_state:
        q = random.choice(retry_questions)
        st.session_state["wrong_retry_qid"] = q["question_id"]
        st.session_state["wrong_retry_feedback"] = None
        st.session_state["wrong_retry_nonce"] = random.randint(1,999999)
    q = get_question(conn, st.session_state["wrong_retry_qid"])
    selected = render_question_block(q, "wrong_retry", show_code=False)
    if st.button("重練送出", key="submit_wrong_retry"):
        result = submit_answer(conn, USER_ID, q["question_id"], selected)
        st.session_state["wrong_retry_feedback"] = result
    if st.session_state.get("wrong_retry_feedback"):
        render_answer_feedback(st.session_state["wrong_retry_feedback"], q)

else:
    st.header("錯題列表")
    summary = get_wrong_answer_summary(conn, USER_ID)
    if summary:
        st.subheader("錯題技能分布")
        st.dataframe(pd.DataFrame(summary), use_container_width=True, hide_index=True)
    wrongs = get_wrong_answers(conn, USER_ID, limit=50)
    if wrongs:
        for item in wrongs:
            with st.expander(f"{item['skill_name']}｜難度 {item['difficulty']}｜{item['answered_at']}"):
                st.write(item["question"])
                st.markdown("**你的答案**")
                st.write(item["selected_answer"])
                st.markdown("**正解**")
                st.info(item["correct_answer"])
                st.markdown("**解釋**")
                st.write(item["explanation"])
    else:
        st.info("目前沒有錯題紀錄。")
