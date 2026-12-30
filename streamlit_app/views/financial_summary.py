import altair as alt
import pandas as pd
import streamlit as st

from database.transactions import get_transactions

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

    st.markdown(
        "<h2 style = 'text-align: center;'>Financial Summary</h2>",
        unsafe_allow_html = True
    )

    if "hide_income" not in st.session_state:
        st.session_state.hide_income = False

    if "hide_expense" not in st.session_state:
        st.session_state.hide_expense = False

    if "hide_balance" not in st.session_state:
        st.session_state.hide_balance = False

    df = df.copy()

    df["Date"] = pd.to_datetime(df["Date"])

    df["Month"] = df["Date"].dt.to_period("M").astype(str)

    all_hidden = (
        st.session_state.hide_income and
        st.session_state.hide_expense and
        st.session_state.hide_balance
    )

    st.button(
        "👁️ Show All" if all_hidden else "🙈 Hide All",
        key = "toggle_all",
        on_click = toggle_all_visibility
    )

    col1, col2 = st.columns(2)

    with col1:
        start_date = st.date_input(
            "Start Date",
            value = df["Date"].min()
        )

    with col2:
        end_date = st.date_input(
            "End Date",
            value = df["Date"].max()
        )

    if start_date > end_date:
        st.error("Start Date cannot be later than End Date.")
        st.stop()

    filtered_df = df[
        (df["Date"] >= pd.Timestamp(start_date)) &
        (df["Date"] < pd.Timestamp(end_date) + pd.Timedelta(days = 1))
    ]

    col1, col2, col3 = st.columns(3)

    with col1:
        total_income = filtered_df[
            filtered_df["Transaction Type"] == "Income"
        ]["Amount"].sum()

        with st.container(border = True, key = "metric_card_income"):
            metric_col, button_col = st.columns([3, 1])

            with metric_col:
                st.markdown("**Total Income**")

            with button_col:
                st.button(
                    "🙈" if st.session_state.hide_income else "👁️",
                    key = "toggle_income",
                    on_click = toggle_visibility,
                    args = ("hide_income",)
                )

            st.markdown(
                f"### {'RM ***' if st.session_state.hide_income else f'RM {total_income:,.2f}'}"
            )

    with col2:
        total_expense = filtered_df[
            filtered_df["Transaction Type"] == "Expense"
        ]["Amount"].sum()

        with st.container(border = True, key = "metric_card_expense"):
            metric_col, button_col = st.columns([3, 1])

            with metric_col:
                st.markdown("**Total Expense**")

            with button_col:
                st.button(
                    "🙈" if st.session_state.hide_expense else "👁️",
                    key = "toggle_expense",
                    on_click = toggle_visibility,
                    args = ("hide_expense",)
                )

            st.markdown(
                f"### {'RM ***' if st.session_state.hide_expense else f'RM {total_expense:,.2f}'}"
            )

    with col3:
        net_balance = total_income - total_expense

        with st.container(border = True, key = "metric_card_balance"):
            metric_col, button_col = st.columns([3, 1])

            with metric_col:
                st.markdown("**Net Balance**")

            with button_col:
                st.button(
                    "🙈" if st.session_state.hide_balance else "👁️",
                    key = "toggle_balance",
                    on_click = toggle_visibility,
                    args = ("hide_balance",)
                )

            st.markdown(
                f"### {'RM ***' if st.session_state.hide_balance else f'RM {net_balance:,.2f}'}"
            )

    monthly_summary = filtered_df.groupby(
        ["Month", "Transaction Type"]
    )["Amount"].sum().unstack(fill_value = 0)

    monthly_summary = monthly_summary.reindex(
        columns = ["Income", "Expense"],
        fill_value = 0
    ).reset_index()

    monthly_summary[["Income", "Expense"]] = monthly_summary[
        ["Income", "Expense"]
    ].astype(float)

    chart_data = monthly_summary.melt(
        id_vars     = "Month",
        value_vars = ["Income", "Expense"],
        var_name    = "Type",
        value_name  = "Amount"
    )

    chart_data["Month"] = pd.to_datetime(
        chart_data["Month"]
    ).dt.strftime("%b %Y")

    chart_data["Amount Display"] = chart_data["Amount"].apply(
        lambda x: f"RM {x:,.2f}"
    )

    st.subheader("Monthly Income vs Expenses")

    chart_type = st.radio(
        "Chart Type",
        ["Grouped", "Stacked"],
        horizontal = True
    )

    chart = alt.Chart(chart_data).mark_bar().encode(
        x = alt.X(
            "Month:N",
            title = "Month"
        ),

        y = alt.Y(
            "Amount:Q",
            title = "Amount (RM)",
            stack = None if chart_type == "Grouped" else "zero"
        ),

        xOffset = alt.XOffset(
            "Type:N"
        ) if chart_type == "Grouped" else alt.value(0),

        color = alt.Color(
            "Type:N",
            title = "Transaction Type",
            scale = alt.Scale(
                domain = ["Income", "Expense"],
                range  = ["#4472C4", "#ED7D31"]
            )
        ),

        tooltip = [
            alt.Tooltip("Month:N",          title = "Month"),
            alt.Tooltip("Amount Display:N", title = "Amount"),
            alt.Tooltip("Type:N",           title = "Type")
        ]
    )

    st.altair_chart(
        chart,
        use_container_width = True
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
        "Description"
    ]
)

if df.empty:
    st.info("No transactions found.")
    st.stop()

financial_summary(df)
