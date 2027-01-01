import hmac
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from config import APP_NAME, APP_VERSION
from streamlit_app.ui.components import sidebar_account, sidebar_brand
from streamlit_app.ui.styles import inject_theme

# Page Configuration

st.set_page_config(
    page_title = f"{APP_NAME} v{APP_VERSION}",
    page_icon  = ":material/savings:",
    layout     = "wide"
)

# Theme

inject_theme("midnight")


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


# Sidebar

def logout():
    st.session_state.clear()
    st.rerun()


with st.sidebar:
    sidebar_brand()
    sidebar_account(logout)

    st.divider()
    st.caption(f"{APP_NAME} v{APP_VERSION}")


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
    ],

    "Manage": [
        st.Page(
            "views/accounts.py",
            title = "Accounts",
            icon = ":material/account_balance_wallet:"
        )
    ]
}

pg = st.navigation(pages)

pg.run()