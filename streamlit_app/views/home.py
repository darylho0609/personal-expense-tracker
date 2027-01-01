from datetime import date, datetime

import streamlit as st

from core.analytics import (
    build_insights,
    category_totals,
    dashboard_summary,
    load_transactions_df,
    monthly_trend,
    recent_transactions,
)
from core.formatting import (
    format_currency,
    format_date,
    format_delta_percent,
    format_percent,
)
from database.accounts import get_account_balances
from streamlit_app.ui.charts import category_donut_chart, monthly_trend_chart
from streamlit_app.ui.components import (
    account_overview,
    insights_list,
    material_icon,
    metric_card,
    recent_transactions_list,
    section_header,
)


def greeting_details():
    hour = datetime.now().hour

    if 5 <= hour < 12:
        return "Good morning", "wb_sunny"

    if 12 <= hour < 18:
        return "Good afternoon", "light_mode"

    return "Good evening", "bedtime"


def delta_direction(value, positive_is_good = True):
    if value is None:
        return None

    if value == 0:
        return "neutral"

    is_positive = value > 0

    if positive_is_good:
        return "positive" if is_positive else "negative"

    return "negative" if is_positive else "positive"


def render_account_overview(balances):
    with st.container(border = True, key = "card_dashboard_accounts"):
        section_header(
            "Account Overview",
            icon     = "account_balance_wallet",
            subtitle = "Current balances across all accounts",
        )

        if balances is None:
            st.error("Failed to retrieve account balances.")
            return

        account_overview(balances)

        if not balances:
            st.page_link(
                "views/accounts.py",
                label               = "Manage accounts",
                icon                = ":material/arrow_forward:",
                use_container_width = True,
            )


def render_empty_dashboard(balances):
    greeting, greeting_icon = greeting_details()

    with st.container(key = "ft_hero"):
        st.markdown(
            f"""
            <div class="ft-hero-content">
                <div class="ft-hero-greeting">
                    <span class="ft-hero-icon">{material_icon(greeting_icon)}</span>
                    <span>{greeting}, Daryl</span>
                </div>
                <p class="ft-hero-sub">Start adding transactions to see your financial overview.</p>
                <div class="ft-hero-date">{material_icon("calendar_month")}{format_date(date.today())}</div>
            </div>
            """,
            unsafe_allow_html = True,
        )

    render_account_overview(balances)

    st.info("No transactions found. Add your first transaction to build your dashboard.")


def dashboard():
    df = load_transactions_df()

    if df is None:
        st.error("Failed to retrieve transactions.")
        return

    balances = get_account_balances(include_inactive=True)

    if df.empty:
        render_empty_dashboard(balances)
        return

    summary = dashboard_summary(df)
    trend_df = monthly_trend(df, periods=6)
    category_df = category_totals(
        df,
        summary["month_start"],
        summary["month_end"],
    )
    recent_df = recent_transactions(df, limit=5)
    insights = build_insights(df, summary, category_df)

    greeting, greeting_icon = greeting_details()
    today_label = format_date(date.today())
    previous_label = summary["previous_month_label"]

    with st.container(key = "ft_hero"):
        st.markdown(
            f"""
            <div class="ft-hero-content">
                <div class="ft-hero-greeting">
                    <span class="ft-hero-icon">{material_icon(greeting_icon)}</span>
                    <span>{greeting}, Daryl</span>
                </div>
                <p class="ft-hero-sub">Here's your financial overview for {summary["month_label"]}.</p>
                <div class="ft-hero-date">{material_icon("calendar_month")}{today_label}</div>
            </div>
            """,
            unsafe_allow_html = True,
        )

    # Financial overview

    income_delta = format_delta_percent(summary["income_delta"])
    expense_delta = format_delta_percent(summary["expense_delta"])
    net_delta = format_delta_percent(summary["net_delta"])

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        metric_card(
            "Total Income",
            format_currency(summary["income"]),
            variant         = "income",
            icon            = "trending_up",
            card_key        = "dashboard_income",
            delta_text      = f"{income_delta} vs {previous_label}" if income_delta else None,
            delta_direction = delta_direction(summary["income_delta"], True),
            delta_icon      = "trending_up" if (summary["income_delta"] or 0) >= 0 else "trending_down",
        )

    with col2:
        metric_card(
            "Total Expenses",
            format_currency(summary["expense"]),
            variant         = "expense",
            icon            = "trending_down",
            card_key        = "dashboard_expense",
            delta_text      = f"{expense_delta} vs {previous_label}" if expense_delta else None,
            delta_direction = delta_direction(summary["expense_delta"], False),
            delta_icon      = "trending_up" if (summary["expense_delta"] or 0) >= 0 else "trending_down",
        )

    with col3:
        metric_card(
            "Net Balance",
            format_currency(summary["net"]),
            variant         = "balance",
            icon            = "account_balance_wallet",
            card_key        = "dashboard_balance",
            delta_text      = f"{net_delta} vs {previous_label}" if net_delta else None,
            delta_direction = delta_direction(summary["net_delta"], True),
            delta_icon      = "trending_up" if (summary["net_delta"] or 0) >= 0 else "trending_down",
        )

    with col4:
        rate_text = (
            format_percent(summary["savings_rate"])
            if summary["savings_rate"] is not None
            else "N/A"
        )

        metric_card(
            "Savings Rate",
            rate_text,
            variant         = "savings",
            icon            = "percent",
            card_key        = "dashboard_savings",
            delta_text      = "of this month's income",
            delta_direction = "neutral",
            delta_icon      = "",
        )

    # Account balances

    render_account_overview(balances)

    # Charts

    trend_col, category_col = st.columns([1.65, 1])

    with trend_col, st.container(border = True, key = "card_dashboard_trend"):
        section_header(
            "Income vs Expenses",
            icon     = "show_chart",
            subtitle = "Last 6 months",
        )
        st.altair_chart(
            monthly_trend_chart(trend_df),
            width = "stretch",
        )

    with category_col, st.container(border = True, key = "card_dashboard_category"):
        section_header(
            "Spending Distribution",
            icon     = "donut_large",
            subtitle = summary["month_label"],
        )

        if category_df.empty:
            st.markdown(
                '<div class="ft-empty-state">No expense data for this month yet.</div>',
                unsafe_allow_html = True,
            )
        else:
            st.altair_chart(
                category_donut_chart(category_df),
                width = "stretch",
            )

    # Recent transactions and insights

    recent_col, insights_col = st.columns([1.55, 1])

    with recent_col, st.container(border = True, key = "card_dashboard_recent"):
        section_header(
            "Recent Transactions",
            icon     = "receipt_long",
            subtitle = "Latest activity",
        )
        recent_transactions_list(recent_df)
        st.page_link(
            "views/transaction_history.py",
            label               = "View all transactions",
            icon                = ":material/arrow_forward:",
            use_container_width = True,
        )

    with insights_col, st.container(border = True, key = "card_dashboard_insights"):
        section_header(
            "Financial Insights",
            icon     = "lightbulb",
            subtitle = "Quick observations from this month",
        )
        insights_list(insights)


dashboard()
