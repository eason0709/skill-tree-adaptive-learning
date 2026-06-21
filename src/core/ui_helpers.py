from __future__ import annotations

from typing import Dict, Iterable, List

import pandas as pd
import streamlit as st

from .question_utils import shuffle_choices
from .question_bank_tools import TYPE_LABELS


def render_question_block(question: Dict, key_prefix: str, show_code: bool = True) -> str | None:
    """Render a multiple choice question and return selected answer."""
    st.markdown(f"**難度：{question.get('difficulty', '-')}/5** ｜ **題型：{TYPE_LABELS.get(question.get('question_type'), question.get('question_type', '未標示'))}**")
    prompt = question.get("prompt") or question.get("question", "")
    st.write(prompt)
    if show_code and question.get("code"):
        st.code(question["code"], language="python")
    nonce = st.session_state.get(f"{key_prefix}_nonce", 0)
    choices = shuffle_choices(question["question_id"], question.get("choices", []), nonce=nonce)
    return st.radio("選擇答案", choices, key=f"{key_prefix}_{question['question_id']}")


def render_answer_feedback(result: Dict, question: Dict | None = None) -> None:
    if result["is_correct"]:
        st.success("答對。")
    else:
        st.error("答錯。")
        st.markdown("**正解**")
        st.info(result["correct_answer"])
    st.markdown("**解釋**")
    st.write(result["explanation"])
    fixed_code = None
    if question:
        fixed_code = question.get("fixed_code")
    if fixed_code:
        st.markdown("**參考修正版程式碼**")
        st.code(fixed_code, language="python")


def dataframe_or_empty(rows: List[Dict], empty_message: str) -> None:
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info(empty_message)


def mastery_status(score: float) -> str:
    if score >= 85:
        return "已掌握"
    if score >= 60:
        return "可進階"
    if score >= 30:
        return "需練習"
    return "未熟悉"
