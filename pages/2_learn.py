import random
import time
from typing import Dict, List, Sequence

import pandas as pd
import streamlit as st

from src.core.code_understanding import get_code_question, get_code_questions_by_skill
from src.core.database import get_question, get_questions_for_skill
from src.core.graph import format_tree_rows
from src.core.learning_flow import get_learning_candidates
from src.core.progress import submit_answer
from src.core.question_bank_tools import TYPE_LABELS
from src.core.question_utils import select_question
from src.core.runtime import USER_ID, get_connection
from src.core.ui_components import hero, inject_app_css, render_badges
from src.core.ui_helpers import render_answer_feedback, render_question_block

st.set_page_config(page_title="Learn", layout="wide")
inject_app_css()
hero("Learn 學習", "v0.9 加入子領域篩選與 300+ 題題庫。先選子領域，再選技能與題型；答對會在 3 秒後自動進入下一題。")

conn = get_connection()
mode = st.radio("學習模式", ["學習地圖", "練習回合", "單元測驗", "程式碼理解題"], horizontal=True)


def _weighted_question_ids(questions: Sequence[Dict], count: int, min_difficulty: int, prefer_practical: bool = True) -> List[str]:
    """Build a non-repeating queue for one practice session."""
    selected: List[str] = []
    exclude: set[str] = set()
    max_count = min(max(1, int(count)), len(questions))
    for _ in range(max_count):
        q = select_question(
            questions,
            target_difficulty=min_difficulty,
            exclude_question_ids=exclude,
            prefer_practical=prefer_practical,
        )
        selected.append(q["question_id"])
        exclude.add(q["question_id"])
    return selected


def _reset_session(prefix: str) -> None:
    for key in list(st.session_state.keys()):
        if key.startswith(prefix):
            del st.session_state[key]


def _init_sequence(prefix: str, question_ids: List[str]) -> None:
    st.session_state[f"{prefix}_queue"] = question_ids
    st.session_state[f"{prefix}_index"] = 0
    st.session_state[f"{prefix}_results"] = []
    st.session_state[f"{prefix}_feedback"] = None
    st.session_state[f"{prefix}_answered"] = False
    st.session_state[f"{prefix}_nonce"] = random.randint(1, 999999)


def _advance_sequence(prefix: str) -> None:
    st.session_state[f"{prefix}_index"] += 1
    st.session_state[f"{prefix}_feedback"] = None
    st.session_state[f"{prefix}_answered"] = False
    st.session_state[f"{prefix}_nonce"] = random.randint(1, 999999)


def _sequence_has_started(prefix: str) -> bool:
    """Return True if a practice/quiz session already has user progress.

    Streamlit reruns the full page after every answer. In v0.7a, the Learn page
    rebuilt the candidate list from updated mastery scores on each rerun. That
    could change widget defaults/config and reset the session queue, so progress
    appeared to jump back to 1/5, 0/5, 0/0.

    This helper lets us freeze an active session until the user explicitly
    restarts it.
    """
    return int(st.session_state.get(f"{prefix}_index", 0)) > 0 or bool(st.session_state.get(f"{prefix}_results", []))


def _ensure_sequence(prefix: str, config: tuple, question_ids: List[str]) -> None:
    """Initialize or safely preserve a question sequence.

    If no sequence exists, create it. If controls changed before the user has
    answered anything, rebuild it. If a session already has progress, preserve
    the queue and results; otherwise a rerun after submit can erase progress.
    """
    config_key = f"{prefix}_config"
    queue_key = f"{prefix}_queue"
    old_config = st.session_state.get(config_key)

    if queue_key not in st.session_state:
        st.session_state[config_key] = config
        _init_sequence(prefix, question_ids)
        return

    if old_config != config and not _sequence_has_started(prefix):
        st.session_state[config_key] = config
        _init_sequence(prefix, question_ids)
        return

    if old_config != config and _sequence_has_started(prefix):
        st.caption("目前回合已開始。選項變更不會套用到進行中的回合；請按重新開始才會套用新設定。")


def _render_sequence_status(prefix: str, title: str) -> bool:
    queue = st.session_state.get(f"{prefix}_queue", [])
    index = int(st.session_state.get(f"{prefix}_index", 0))
    results = st.session_state.get(f"{prefix}_results", [])
    total = len(queue)
    done = min(index, total)
    correct = sum(1 for r in results if r.get("is_correct"))

    st.markdown(f"### {title}")
    c1, c2, c3 = st.columns(3)
    c1.metric("目前題號", f"{min(index + 1, total)}/{total}" if total else "0/0")
    c2.metric("已完成", f"{done}/{total}")
    c3.metric("目前答對", f"{correct}/{len(results)}" if results else "0/0")
    st.progress(done / total if total else 0)

    if total == 0:
        st.info("目前沒有題目。")
        return False

    if index >= total:
        accuracy = correct / total if total else 0
        st.success(f"本回合完成：{correct}/{total}，正確率 {accuracy * 100:.1f}%")
        return False
    return True


def _render_auto_advance(prefix: str, is_last: bool) -> None:
    if is_last:
        st.info("答對。本回合最後一題，3 秒後顯示完成結果。")
    else:
        st.info("答對。3 秒後自動進入下一題。")
    time.sleep(3)
    _advance_sequence(prefix)
    st.rerun()


def _render_question_flow(prefix: str, question: Dict, show_code: bool = False) -> None:
    selected = render_question_block(question, prefix, show_code=show_code)
    answered = st.session_state.get(f"{prefix}_answered", False)
    feedback = st.session_state.get(f"{prefix}_feedback")
    queue = st.session_state.get(f"{prefix}_queue", [])
    index = int(st.session_state.get(f"{prefix}_index", 0))
    is_last = index >= len(queue) - 1

    if not answered:
        if st.button("確認答案", key=f"{prefix}_submit"):
            result = submit_answer(conn, USER_ID, question["question_id"], selected)
            st.session_state[f"{prefix}_feedback"] = result
            st.session_state[f"{prefix}_answered"] = True
            st.session_state[f"{prefix}_results"].append(
                {
                    "question_id": question["question_id"],
                    "selected_answer": selected,
                    "is_correct": result["is_correct"],
                }
            )
            if result["is_correct"]:
                render_answer_feedback(result, question)
                _render_auto_advance(prefix, is_last=is_last)
            else:
                st.rerun()
    else:
        if feedback:
            render_answer_feedback(feedback, question)
        col1, col2 = st.columns([1, 1])
        with col1:
            if st.button("重答本題", key=f"{prefix}_retry"):
                st.session_state[f"{prefix}_feedback"] = None
                st.session_state[f"{prefix}_answered"] = False
                st.session_state[f"{prefix}_nonce"] = random.randint(1, 999999)
                st.rerun()
        with col2:
            if st.button("看完解釋，進入下一題", key=f"{prefix}_next"):
                _advance_sequence(prefix)
                st.rerun()


def _filter_by_domain(candidates: List[Dict], key: str) -> List[Dict]:
    domains = ["全部"] + sorted({c.get("domain_name", "General") for c in candidates})
    selected_domain = st.selectbox("選擇子領域", domains, key=key)
    if selected_domain == "全部":
        return candidates
    return [c for c in candidates if c.get("domain_name", "General") == selected_domain]


if mode == "學習地圖":
    candidates = get_learning_candidates(conn, USER_ID)
    candidates = _filter_by_domain(candidates, "map_domain")
    st.dataframe(pd.DataFrame(format_tree_rows(candidates)), use_container_width=True, hide_index=True)
    st.info("到『練習回合』或『單元測驗』開始答題。")

elif mode == "練習回合":
    candidates = get_learning_candidates(conn, USER_ID)
    candidates = _filter_by_domain(candidates, "practice_domain")
    if not candidates:
        st.info("目前沒有可學技能。")
        st.stop()

    skill_name_to_id = {s["name"]: s["skill_id"] for s in candidates}
    selected_skill_name = st.selectbox("選擇技能", list(skill_name_to_id.keys()))
    skill_id = skill_name_to_id[selected_skill_name]
    min_difficulty = st.slider("最低難度", 1, 5, 3)
    session_len = st.slider("本回合題數", 3, 10, 5)

    questions = get_questions_for_skill(conn, skill_id)
    qtypes = sorted(set(q.get("question_type", "mcq") for q in questions))
    selected_types = st.multiselect("題型", qtypes, default=qtypes, format_func=lambda x: TYPE_LABELS.get(x, x))
    filtered = [q for q in questions if q.get("question_type", "mcq") in selected_types]
    config = (skill_id, min_difficulty, session_len, tuple(selected_types))

    if not filtered:
        st.warning("沒有符合條件的題目。")
        st.stop()

    _ensure_sequence(
        "learn_practice",
        config,
        _weighted_question_ids(filtered, session_len, min_difficulty, prefer_practical=True),
    )

    col_a, col_b = st.columns([1, 1])
    with col_a:
        if st.button("重新開始此練習回合", key="practice_restart"):
            _init_sequence("learn_practice", _weighted_question_ids(filtered, session_len, min_difficulty, prefer_practical=True))
            st.rerun()
    with col_b:
        st.caption("答對會自動前進；答錯會停留並顯示正解與解釋。")

    if _render_sequence_status("learn_practice", f"練習回合：{selected_skill_name}"):
        qid = st.session_state["learn_practice_queue"][st.session_state["learn_practice_index"]]
        q = get_question(conn, qid)
        render_badges([TYPE_LABELS.get(q.get("question_type"), q.get("question_type")), f"難度 {q.get('difficulty')}/5"])
        _render_question_flow("learn_practice", q, show_code=False)

elif mode == "單元測驗":
    candidates = get_learning_candidates(conn, USER_ID)
    candidates = _filter_by_domain(candidates, "quiz_domain")
    if not candidates:
        st.info("目前沒有可學技能。")
        st.stop()

    skill_name_to_id = {s["name"]: s["skill_id"] for s in candidates}
    selected_skill_name = st.selectbox("選擇測驗技能", list(skill_name_to_id.keys()))
    skill_id = skill_name_to_id[selected_skill_name]
    num_questions = st.slider("題數", 3, 10, 5)
    min_difficulty = st.slider("最低難度", 1, 5, 3, key="quiz_min_diff")
    questions = get_questions_for_skill(conn, skill_id)
    config = (skill_id, num_questions, min_difficulty)

    _ensure_sequence(
        "unit_quiz",
        config,
        _weighted_question_ids(questions, num_questions, min_difficulty, prefer_practical=True),
    )

    if st.button("重新開始測驗", key="quiz_restart"):
        _init_sequence("unit_quiz", _weighted_question_ids(questions, num_questions, min_difficulty, prefer_practical=True))
        st.rerun()

    if _render_sequence_status("unit_quiz", f"單元測驗：{selected_skill_name}"):
        qid = st.session_state["unit_quiz_queue"][st.session_state["unit_quiz_index"]]
        q = get_question(conn, qid)
        render_badges([TYPE_LABELS.get(q.get("question_type"), q.get("question_type")), f"難度 {q.get('difficulty')}/5"])
        _render_question_flow("unit_quiz", q, show_code=False)

else:
    st.write("這裡不要求你寫完整程式，而是訓練你判斷 code 的功能、bug、資料處理風險與評估陷阱。")
    candidates = get_learning_candidates(conn, USER_ID)
    candidates = _filter_by_domain(candidates, "code_domain")
    skill_options = {"全部": None}
    skill_options.update({s["name"]: s["skill_id"] for s in candidates})
    selected_skill_name = st.selectbox("選擇技能", list(skill_options.keys()))
    min_difficulty = st.slider("最低難度", 1, 5, 4, key="code_min_diff")
    session_len = st.slider("本回合題數", 3, 10, 5, key="code_session_len")
    code_questions = get_code_questions_by_skill(skill_options[selected_skill_name], min_difficulty=min_difficulty)
    config = (skill_options[selected_skill_name], min_difficulty, session_len)

    if not code_questions:
        st.info("目前沒有符合條件的程式碼理解題。")
        st.stop()

    ids = [q["question_id"] for q in random.sample(code_questions, k=min(session_len, len(code_questions)))]
    _ensure_sequence("code_understanding", config, ids)

    if st.button("重新開始程式碼理解回合", key="code_restart"):
        ids = [q["question_id"] for q in random.sample(code_questions, k=min(session_len, len(code_questions)))]
        _init_sequence("code_understanding", ids)
        st.rerun()

    if _render_sequence_status("code_understanding", "程式碼理解題"):
        qid = st.session_state["code_understanding_queue"][st.session_state["code_understanding_index"]]
        q = get_code_question(qid)
        render_badges(q.get("tags", []))
        _render_question_flow("code_understanding", q, show_code=True)
