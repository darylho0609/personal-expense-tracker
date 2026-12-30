"""Theme tokens for FinTrack.

Midnight is the active theme. Keeping the tokens in Python means the CSS and
Altair charts read from the same palette instead of duplicating hex values.
"""

THEMES = {
    "midnight": {
        "label": "Midnight",
        "mode": "dark",
        "colors": {
            "bg_0": "#050816",
            "bg_1": "#0B1026",
            "bg_2": "#111A3A",
            "surface": "rgba(20, 26, 54, 0.86)",
            "surface_2": "#1B2347",
            "surface_3": "#0D1330",
            "border": "rgba(148, 163, 255, 0.16)",
            "border_strong": "rgba(148, 163, 255, 0.30)",
            "text": "#F4F7FF",
            "text_muted": "#AAB4D9",
            "text_dim": "#7E8BB8",
            "primary": "#6C8CFF",
            "primary_2": "#8B5CF6",
            "income": "#34D399",
            "expense": "#FB7185",
            "balance": "#60A5FA",
            "savings": "#A78BFA",
            "warning": "#FBBF24",
            "danger": "#E11D48",
        },
        "chart": {
            "income": "#34D399",
            "expense": "#FB7185",
            "grid": "rgba(148, 163, 255, 0.10)",
            "axis": "#9AA6CF",
            "category": [
                "#38BDF8",
                "#A78BFA",
                "#34D399",
                "#FBBF24",
                "#FB7185",
                "#2DD4BF",
            ],
        },
        "radius": {
            "card": "20px",
            "control": "12px",
            "small": "10px",
        },
        "shadow": {
            "card": "0 18px 45px rgba(0, 0, 0, 0.35)",
            "glow": "0 10px 30px rgba(108, 140, 255, 0.28)",
        },
    }
}

DEFAULT_THEME = "midnight"


def get_theme(name=DEFAULT_THEME):
    return THEMES.get(name, THEMES[DEFAULT_THEME])
