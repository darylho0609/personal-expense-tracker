import hmac
import os
import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Page Configuration

st.set_page_config(
    page_title = "Personal Expense Tracker",
    page_icon  = ":material/savings:",
    layout     = "wide"
)

# Mobile Responsive Layout

st.markdown(
    """
    <style>
    h1, h2 {
        text-align: center;
    }

    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.75rem !important;
            padding-right: 0.75rem !important;
            padding-top: 2.5rem !important;
            padding-bottom: 2rem !important;
        }

        h1 {
            font-size: 1.75rem !important;
            line-height: 1.2 !important;
        }

        h2 {
            font-size: 1.4rem !important;
        }

        h3 {
            font-size: 1.15rem !important;
        }

        /* Stack multi-column layouts vertically on small screens */
        [data-testid="stHorizontalBlock"] {
            flex-direction: column !important;
            gap: 0.5rem !important;
        }

        [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
            flex: 1 1 100% !important;
            width: 100% !important;
            min-width: 0 !important;
        }

        /* Keep the metric title and hide/show button on one row */
        [class*="st-key-metric_card_"] [data-testid="stHorizontalBlock"] {
            flex-direction: row !important;
            align-items: center !important;
        }

        [class*="st-key-metric_card_"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child {
            flex: 1 1 auto !important;
            width: auto !important;
        }

        [class*="st-key-metric_card_"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child {
            flex: 0 0 auto !important;
            width: auto !important;
        }

        /* Full-width buttons are easier to tap on mobile */
        .stButton > button,
        .stDownloadButton > button {
            width: 100%;
        }

        [class*="st-key-metric_card_"] .stButton > button {
            width: auto;
        }

        [data-testid="stDataFrame"] {
            font-size: 0.85rem;
        }

        [data-testid="stRadio"] > div {
            flex-wrap: wrap;
        }

        div[role="dialog"] {
            padding: 1rem !important;
        }
    }
    </style>
    """,
    unsafe_allow_html = True
)


# Authentication

# Pages live in "views/" instead of "pages/". Streamlit auto-discovers a
# sibling "pages/" folder when st.navigation() has not run yet (for example,
# while the login gate calls st.stop()), which would show an unwanted default
# sidebar before login.

def check_password():

    if st.session_state.get("authenticated", False):
        return True

    expected_password = os.environ.get("APP_PASSWORD")

    if not expected_password:
        try:
            expected_password = st.secrets["APP_PASSWORD"]
        except Exception:
            expected_password = None

    if not expected_password:
        st.error("APP_PASSWORD is not configured.")
        return False

    def verify():
        entered = st.session_state.get("password", "")

        if hmac.compare_digest(entered, expected_password):
            st.session_state.authenticated = True
            st.session_state.login_error = False
        else:
            st.session_state.login_error = True

    st.markdown("## :material/savings: Personal Expense Tracker")

    st.text_input(
        "Password",
        type      = "password",
        key       = "password",
        on_change = verify
    )

    if st.session_state.get("login_error", False):
        st.error("Wrong password")

    return False


if not check_password():
    st.stop()


# Navigation

pages = {
    "Main": [
        st.Page(
            "views/home.py",
            title = "Home",
            icon = ":material/home:",
            default = True
        )
    ],

    "Finance": [
        st.Page(
            "views/add_transaction.py",
            title = "Add Transaction",
            icon = ":material/add:"
        ),

        st.Page(
            "views/transaction_history.py",
            title = "Transaction History",
            icon = ":material/receipt_long:"
        ),

        st.Page(
            "views/financial_summary.py",
            title = "Financial Summary",
            icon = ":material/bar_chart:"
        )
    ]
}

pg = st.navigation(pages)

pg.run()