import pandas as pd
import streamlit as st

from core.analytics import monthly_totals
from core.formatting import format_currency
from database.transactions import get_transactions
from streamlit_app.ui.charts import financial_summary_chart
from streamlit_app.ui.components import metric_card, page_header, section_header


# Toggle Visibility

def toggle_visibility(key):
    st.session_state[key] = not st.session_state[key]


def toggle_all_visibility():
    all_hidden = (
        st.session_state.hide_income and
        st.session_state.hide_expense and
        st.session_state.hide_balance
    )

    new_state = not all_hidden

    st.session_state.hide_income = new_state
    st.session_state.hide_expense = new_state
    st.session_state.hide_balance = new_state


def financial_summary(df):

    page_header(
        "Financial Summary",
        "bar_chart",
        "Track your income, expenses and balance over time.",
    )

    if "hide_income" not in st.session_state:
        st.session_state.hide_income = False

    if "hide_expense" not in st.session_state:
        st.session_state.hide_expense = False

    if "hide_balance" not in st.session_state:
        st.session_state.hide_balance = False

    df = df.copy()
    df["Date"] = pd.to_datetime(df["Date"])

    all_hidden = (
        st.session_state.hide_income and
        st.session_state.hide_expense and
        st.session_state.hide_balance
    )

    with st.container(border = True, key = "card_summary_filter"):

        col1, col2, col3 = st.columns(
            [2, 2, 1],
            vertical_alignment = "bottom"
        )

        with col1:
            start_date = st.date_input(
                "Start Date",
                value = df["Date"].min().date(),
                key   = "summary_start_date"
            )

        with col2:
            end_date = st.date_input(
                "End Date",
                value = df["Date"].max().date(),
                key   = "summary_end_date"
            )

        with col3:
            st.button(
                "Show All" if all_hidden else "Hide All",
                icon                = ":material/visibility:" if all_hidden else ":material/visibility_off:",
                key                 = "toggle_all",
                on_click            = toggle_all_visibility,
                use_container_width = True
            )

    if start_date > end_date:
        st.error("Start Date cannot be later than End Date.")
        st.stop()

    filtered_df = df[
        (df["Date"] >= pd.Timestamp(start_date)) &
        (df["Date"] < pd.Timestamp(end_date) + pd.Timedelta(days = 1))
    ]

    total_income = filtered_df[
        filtered_df["Transaction Type"] == "Income"
    ]["Amount"].sum()

    total_expense = filtered_df[
        filtered_df["Transaction Type"] == "Expense"
    ]["Amount"].sum()

    net_balance = total_income - total_expense

    col1, col2, col3 = st.columns(3)

    with col1:
        metric_card(
            "Total Income",
            format_currency(total_income),
            variant      = "income",
            icon         = "trending_up",
            card_key     = "income",
            hidden       = st.session_state.hide_income,
            toggle_key   = "toggle_income",
            on_click     = toggle_visibility,
            toggle_args  = ("hide_income",),
        )

    with col2:
        metric_card(
            "Total Expense",
            format_currency(total_expense),
            variant      = "expense",
            icon         = "trending_down",
            card_key     = "expense",
            hidden       = st.session_state.hide_expense,
            toggle_key   = "toggle_expense",
            on_click     = toggle_visibility,
            toggle_args  = ("hide_expense",),
        )

    with col3:
        metric_card(
            "Net Balance",
            format_currency(net_balance),
            variant      = "balance",
            icon         = "account_balance_wallet",
            card_key     = "balance",
            hidden       = st.session_state.hide_balance,
            toggle_key   = "toggle_balance",
            on_click     = toggle_visibility,
            toggle_args  = ("hide_balance",),
        )

    section_header(
        "Monthly Income vs Expenses",
        icon     = "show_chart",
        subtitle = "Compare income and expenses by month.",
    )

    if filtered_df.empty:
        st.info("No transactions found in the selected date range.")
        return

    monthly_summary = monthly_totals(filtered_df)

    chart_type = st.radio(
        "Chart Type",
        ["Grouped", "Stacked"],
        horizontal = True,
        key        = "summary_chart_type"
    )

    chart = financial_summary_chart(monthly_summary, chart_type)

    with st.container(border = True, key = "card_summary_chart"):
        st.altair_chart(
            chart,
            width = "stretch"
        )


transactions = get_transactions()

if transactions is None:
    st.error("Failed to retrieve transactions.")
    st.stop()

df = pd.DataFrame.from_records(
    transactions,
    columns = [
        "ID",
        "Transaction Type",
        "Category",
        "Amount",
        "Date",
        "Description",
        "Account ID",
        "Account"
    ]
)

if df.empty:
    st.info("No transactions found.")
    st.stop()

financial_summary(df)
