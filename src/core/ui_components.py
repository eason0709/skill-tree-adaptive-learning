from __future__ import annotations

from typing import Dict, Iterable, List

import streamlit as st


def inject_app_css() -> None:
    st.markdown(
        """
        <style>
        .block-container {padding-top: 2rem; padding-bottom: 3rem;}
        .hero-card {
            padding: 1.2rem 1.4rem;
            border-radius: 18px;
            border: 1px solid rgba(120,120,120,0.25);
            background: linear-gradient(135deg, rgba(80,120,255,0.12), rgba(120,120,120,0.06));
            margin-bottom: 1rem;
        }
        .task-card {
            padding: 1rem;
            border-radius: 16px;
            border: 1px solid rgba(120,120,120,0.22);
            background: rgba(120,120,120,0.06);
            min-height: 130px;
        }
        .skill-card {
            padding: 0.9rem 1rem;
            border-radius: 14px;
            border: 1px solid rgba(120,120,120,0.22);
            margin-bottom: 0.55rem;
            background: rgba(120,120,120,0.04);
        }
        .badge {
            display: inline-block;
            padding: 0.18rem 0.5rem;
            border-radius: 999px;
            border: 1px solid rgba(120,120,120,0.3);
            font-size: 0.78rem;
            margin-right: 0.25rem;
            margin-bottom: 0.25rem;
        }
        .muted {color: rgba(120,120,120,0.95); font-size: 0.9rem;}
        </style>
        """,
        unsafe_allow_html=True,
    )


def hero(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="hero-card">
          <h2 style="margin:0 0 0.3rem 0;">{title}</h2>
          <div class="muted">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def task_card(title: str, value: str, detail: str) -> None:
    st.markdown(
        f"""
        <div class="task-card">
          <div class="muted">{title}</div>
          <h3 style="margin:0.35rem 0;">{value}</h3>
          <div>{detail}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def badge(text: str) -> str:
    return f'<span class="badge">{text}</span>'


def render_badges(labels: Iterable[str]) -> None:
    html = "".join(badge(str(label)) for label in labels if label)
    if html:
        st.markdown(html, unsafe_allow_html=True)


def skill_card(name: str, mastery: float, status: str, details: str = "") -> None:
    st.markdown(
        f"""
        <div class="skill-card">
          <b>{name}</b> <span class="badge">{status}</span>
          <div class="muted">掌握度 {mastery:.1f}%</div>
          <progress value="{max(0,min(100,mastery))}" max="100" style="width:100%; height: 14px;"></progress>
          <div style="margin-top:0.35rem;">{details}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
