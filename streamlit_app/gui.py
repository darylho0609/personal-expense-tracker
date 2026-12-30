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
    page_icon  = "💰",
    layout     = "wide"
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

    st.markdown(
        "<h2 style = 'text-align: center;'>💰 Personal Expense Tracker</h2>",
        unsafe_allow_html = True
    )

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
            icon = "🏠",
            default = True
        )
    ],

    "Finance": [
        st.Page(
            "views/add_transaction.py",
            title = "Add Transaction",
            icon = "➕"
        ),

        st.Page(
            "views/transaction_history.py",
            title = "Transaction History",
            icon = "📋"
        ),

        st.Page(
            "views/financial_summary.py",
            title = "Financial Summary",
            icon = "📊"
        )
    ]
}

pg = st.navigation(pages)

pg.run()