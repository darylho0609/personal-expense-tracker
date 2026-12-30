import altair as alt
import pandas as pd
import streamlit as st

from database.transactions import get_transactions

SUMMARY_CSS = """
<style>
.summary-subtitle {
    text-align: center;
    opacity: 0.65;
    margin-top: -0.5rem;
    margin-bottom: 1.25rem;
}

.metric-title {
    font-size: 0.9rem;
    font-weight: 600;
    letter-spacing: 0.02em;
    opacity: 0.8;
}

.metric-value {
    font-size: 1.9rem;
    font-weight: 700;
    line-height: 1.25;
    margin-top: 0.35rem;
    white-space: nowrap;
}

.metric-value.income {
    color: #2e9e6b;
}

.metric-value.expense {
    color: #e76f51;
}

.metric-value.balance {
    color: #4c8bf5;
}

/* Summary metric cards: one HTML block for the text, and an absolutely
   positioned icon button so the columns cannot push the text around. */
[class*="st-key-metric_card_"] {
    position: relative;
    gap: 0 !important;
    padding: 1rem 1.15rem !important;
}

[class*="st-key-metric_card_"] [data-testid="stMarkdownContainer"] {
    margin-bottom: 0 !important;
}

[class*="st-key-metric_card_"] [class*="st-key-toggle_"] {
    position: absolute !important;
    top: 0.65rem;
    right: 0.65rem;
    width: auto !important;
}

[class*="st-key-metric_card_"] [class*="st-key-toggle_"] button {
    width: 2rem !important;
    height: 2rem !important;
    min-height: 2rem !important;
    padding: 0 !important;
    line-height: 1 !important;
}

@media (max-width: 768px) {
    .metric-value {
        font-size: 1.6rem;
    }
}
</style>
"""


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


def render_metric_card(title, value, value_class, card_key, button_key, hidden, state_key):

    with st.container(border = True, key = f"metric_card_{card_key}"):

        st.markdown(
            f"""
            <div class = 'metric-title'>{title}</div>
            <div class = 'metric-value {value_class}'>{value}</div>
            """,
            unsafe_allow_html = True
        )

        st.button(
            "",
            icon     = ":material/visibility_off:" if hidden else ":material/visibility:",
            type     = "tertiary",
            key      = button_key,
            help     = f"Show or hide {title}",
            on_click = toggle_visibility,
            args     = (state_key,)
        )


def financial_summary(df):

    st.markdown(SUMMARY_CSS, unsafe_allow_html = True)

    st.markdown("## :material/bar_chart: Financial Summary")

    st.markdown(
        "<p class = 'summary-subtitle'>Track your income, expenses and balance over time.</p>",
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

    with st.container(border = True, key = "summary_filter"):

        col1, col2, col3 = st.columns(
            [2, 2, 1],
            vertical_alignment = "bottom"
        )

        with col1:
            start_date = st.date_input(
                "Start Date",
                value = df["Date"].min().date()
            )

        with col2:
            end_date = st.date_input(
                "End Date",
                value = df["Date"].max().date()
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
        render_metric_card(
            "Total Income",
            "RM ***" if st.session_state.hide_income else f"RM {total_income:,.2f}",
            "income",
            "income",
            "toggle_income",
            st.session_state.hide_income,
            "hide_income"
        )

    with col2:
        render_metric_card(
            "Total Expense",
            "RM ***" if st.session_state.hide_expense else f"RM {total_expense:,.2f}",
            "expense",
            "expense",
            "toggle_expense",
            st.session_state.hide_expense,
            "hide_expense"
        )

    with col3:
        render_metric_card(
            "Net Balance",
            "RM ***" if st.session_state.hide_balance else f"RM {net_balance:,.2f}",
            "balance",
            "balance",
            "toggle_balance",
            st.session_state.hide_balance,
            "hide_balance"
        )

    st.subheader("Monthly Income vs Expenses")

    if filtered_df.empty:
        st.info("No transactions found in the selected date range.")
        return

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

    monthly_summary = monthly_summary.sort_values("Month")

    month_order = pd.to_datetime(
        monthly_summary["Month"]
    ).dt.strftime("%b %Y").tolist()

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

    chart_type = st.radio(
        "Chart Type",
        ["Grouped", "Stacked"],
        horizontal = True,
        key        = "summary_chart_type"
    )

    chart = alt.Chart(chart_data).mark_bar(
        cornerRadiusTopLeft  = 4,
        cornerRadiusTopRight = 4
    ).encode(
        x = alt.X(
            "Month:N",
            title = None,
            sort  = month_order,
            axis  = alt.Axis(labelAngle = 0, labelLimit = 100)
        ),

        y = alt.Y(
            "Amount:Q",
            title = "Amount (RM)",
            stack = None if chart_type == "Grouped" else "zero",
            axis  = alt.Axis(format = ",.0f")
        ),

        xOffset = alt.XOffset(
            "Type:N"
        ) if chart_type == "Grouped" else alt.value(0),

        color = alt.Color(
            "Type:N",
            title = None,
            scale = alt.Scale(
                domain = ["Income", "Expense"],
                range  = ["#2e9e6b", "#e76f51"]
            ),
            legend = alt.Legend(orient = "top")
        ),

        tooltip = [
            alt.Tooltip("Month:N",          title = "Month"),
            alt.Tooltip("Amount Display:N", title = "Amount"),
            alt.Tooltip("Type:N",           title = "Type")
        ]
    ).properties(
        height = 380
    ).configure_view(
        strokeWidth = 0
    ).configure_axis(
        gridOpacity = 0.15,
        domain      = False,
        labelFontSize = 12,
        titleFontSize = 12
    ).configure_legend(
        labelFontSize = 12
    )

    with st.container(border = True):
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
