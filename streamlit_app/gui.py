import sys
from pathlib import Path

import streamlit as st

print("HELLO WORLD")

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Page Configuration

st.set_page_config(
    page_title = "Personal Expense Tracker",
    page_icon  = "💰",
    layout     = "wide"
)


# Navigation

pages = {
    "Main": [
        st.Page(
            "pages/home.py",
            title = "Home",
            icon = "🏠",
            default = True
        )
    ],

    "Finance": [
        st.Page(
            "pages/add_transaction.py",
            title = "Add Transaction",
            icon = "➕"
        ),

        st.Page(
            "pages/transaction_history.py",
            title = "Transaction History",
            icon = "📋"
        ),

        st.Page(
            "pages/financial_summary.py",
            title = "Financial Summary",
            icon = "📊"
        )
    ]
}

pg = st.navigation(pages)

pg.run()