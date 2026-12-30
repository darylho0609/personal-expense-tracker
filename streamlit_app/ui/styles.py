"""Load and inject the FinTrack theme CSS.

CSS lives in separate files under ``ui/styles/`` so Python files stay focused
on layout and logic instead of long style strings.
"""

from functools import lru_cache
from pathlib import Path

import streamlit as st

from streamlit_app.ui.themes import DEFAULT_THEME, get_theme

STYLE_DIR = Path(__file__).resolve().parent / "styles"

CSS_FILES = (
    "base.css",
    "midnight.css",
    "components.css",
    "dashboard.css",
    "responsive.css",
)


def build_css_variables(theme):
    colors = theme["colors"]
    chart = theme["chart"]
    radius = theme["radius"]
    shadow = theme["shadow"]

    variables = {
        "--ft-bg-0": colors["bg_0"],
        "--ft-bg-1": colors["bg_1"],
        "--ft-bg-2": colors["bg_2"],
        "--ft-surface": colors["surface"],
        "--ft-surface-2": colors["surface_2"],
        "--ft-surface-3": colors["surface_3"],
        "--ft-border": colors["border"],
        "--ft-border-strong": colors["border_strong"],
        "--ft-text": colors["text"],
        "--ft-text-muted": colors["text_muted"],
        "--ft-text-dim": colors["text_dim"],
        "--ft-primary": colors["primary"],
        "--ft-primary-2": colors["primary_2"],
        "--ft-income": colors["income"],
        "--ft-expense": colors["expense"],
        "--ft-balance": colors["balance"],
        "--ft-savings": colors["savings"],
        "--ft-warning": colors["warning"],
        "--ft-danger": colors["danger"],
        "--ft-chart-grid": chart["grid"],
        "--ft-chart-axis": chart["axis"],
        "--ft-radius-card": radius["card"],
        "--ft-radius-control": radius["control"],
        "--ft-radius-small": radius["small"],
        "--ft-shadow-card": shadow["card"],
        "--ft-shadow-glow": shadow["glow"],
    }

    return ":root {\n" + "\n".join(
        f"    {name}: {value};" for name, value in variables.items()
    ) + "\n}\n"


@lru_cache(maxsize=4)
def load_css(theme_name=DEFAULT_THEME):
    theme = get_theme(theme_name)

    parts = [build_css_variables(theme)]

    for filename in CSS_FILES:
        path = STYLE_DIR / filename
        if path.exists():
            parts.append(path.read_text(encoding="utf-8"))

    return "\n".join(parts)


def inject_theme(theme_name=DEFAULT_THEME):
    css = load_css(theme_name)
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
