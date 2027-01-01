"""Reusable FinTrack UI components."""

import html

import streamlit as st

from core.formatting import format_currency, format_date

CATEGORY_ICONS = {
    "food": "restaurant",
    "beverage": "local_cafe",
    "transport": "directions_bus",
    "transportation": "directions_bus",
    "entertainment": "movie",
    "education": "school",
    "shopping": "shopping_bag",
    "bills": "receipt_long",
    "salary": "work",
    "allowance": "account_balance_wallet",
    "scholarship": "school",
    "other income": "payments",
    "other expense": "more_horiz",
}


def material_icon(name, extra_class=""):
    safe_name = html.escape(str(name))
    safe_class = html.escape(extra_class)
    return f'<span class="ft-mat {safe_class}" aria-hidden="true">{safe_name}</span>'


ACCOUNT_ICONS = {
    "cash": "payments",
    "bank": "account_balance",
    "e-wallet": "wallet",
    "credit": "credit_card",
    "other": "account_balance_wallet",
}


def category_icon(category):
    key = str(category).strip().lower()
    return CATEGORY_ICONS.get(key, "category")


def account_icon(account_type):
    key = str(account_type).strip().lower()
    return ACCOUNT_ICONS.get(key, "account_balance_wallet")


def account_overview(balances, total_balance=None):
    if not balances:
        st.markdown(
            '<div class="ft-empty-state">No accounts yet. '
            'Create an account to start tracking balances.</div>',
            unsafe_allow_html = True,
        )
        return

    rows = []

    for account in balances:
        name = html.escape(str(account["account_name"]))
        account_type = html.escape(str(account["account_type"]))
        is_active = bool(account["is_active"])
        archived_badge = (
            "" if is_active
            else '<span class="ft-account-badge">Archived</span>'
        )
        row_class = "ft-account-row" if is_active else "ft-account-row ft-account-archived"
        balance_value = float(account["current_balance"])
        balance_class = " ft-account-balance-negative" if balance_value < 0 else ""

        rows.append(
            f'<div class="{row_class}">'
            f'<div class="ft-account-main">'
            f'<span class="ft-account-icon">{material_icon(account_icon(account["account_type"]))}</span>'
            f'<div>'
            f'<div class="ft-account-name">{name}{archived_badge}</div>'
            f'<div class="ft-account-meta">{account_type}</div>'
            f'</div>'
            f'</div>'
            f'<div class="ft-account-balance{balance_class}">{format_currency(balance_value)}</div>'
            f'</div>'
        )

    if total_balance is None:
        total_balance = sum(
            (account["current_balance"] for account in balances),
            0,
        )

    st.markdown(
        f'<div class="ft-account-overview">'
        f'<div class="ft-account-row ft-account-head">'
        f'<div>Account</div><div>Balance</div>'
        f'</div>'
        f'{"".join(rows)}'
        f'<div class="ft-account-row ft-account-total">'
        f'<div>Total Balance</div>'
        f'<div>{format_currency(float(total_balance))}</div>'
        f'</div>'
        f'</div>',
        unsafe_allow_html = True,
    )


def page_header(title, icon, subtitle=None):
    subtitle_html = ""

    if subtitle:
        subtitle_html = (
            f'<p class="ft-page-subtitle">{html.escape(subtitle)}</p>'
        )

    st.markdown(
        f"""
        <div class="ft-page-header">
            <div class="ft-page-title">
                <span class="ft-page-icon">{material_icon(icon)}</span>
                <span>{html.escape(title)}</span>
            </div>
            {subtitle_html}
        </div>
        """,
        unsafe_allow_html = True,
    )


def section_header(title, icon=None, subtitle=None):
    icon_html = ""

    if icon:
        icon_html = material_icon(icon)

    subtitle_html = ""

    if subtitle:
        subtitle_html = (
            f'<p class="ft-section-subtitle">{html.escape(subtitle)}</p>'
        )

    st.markdown(
        f"""
        <div class="ft-section-head">
            <div class="ft-section-title">{icon_html}<span>{html.escape(title)}</span></div>
            {subtitle_html}
        </div>
        """,
        unsafe_allow_html = True,
    )


def metric_card(
    title,
    value,
    variant="balance",
    icon="payments",
    card_key="card",
    delta_text=None,
    delta_direction=None,
    delta_icon=None,
    hidden=False,
    toggle_key=None,
    on_click=None,
    toggle_args=(),
):
    displayed_value = "RM ***" if hidden else value

    delta_html = ""

    if delta_text:
        direction = delta_direction or "neutral"

        if delta_icon is None:
            icon_name = {
                "positive": "trending_up",
                "negative": "trending_down",
                "neutral": "remove",
            }.get(direction, "remove")
        else:
            icon_name = delta_icon

        icon_html = material_icon(icon_name) if icon_name else ""

        delta_html = (
            f'<div class="ft-metric-delta ft-delta-{direction}">'
            f'{icon_html}<span>{html.escape(str(delta_text))}</span>'
            f'</div>'
        )

    with st.container(border = True, key = f"metric_card_{card_key}"):
        st.markdown(
            f"""
            <div class="ft-metric-body">
                <div class="ft-metric-head">
                    <span class="ft-metric-icon ft-icon-{variant}">{material_icon(icon)}</span>
                    <div class="ft-metric-title">{html.escape(title)}</div>
                </div>
                <div class="ft-metric-value ft-value-{variant}">{html.escape(str(displayed_value))}</div>
                {delta_html}
            </div>
            """,
            unsafe_allow_html = True,
        )

        if toggle_key:
            st.button(
                "",
                icon     = ":material/visibility_off:" if hidden else ":material/visibility:",
                type     = "tertiary",
                key      = toggle_key,
                help     = f"Show or hide {title}",
                on_click = on_click,
                args     = toggle_args,
            )


def recent_transactions_list(df):
    if df.empty:
        st.markdown(
            '<div class="ft-empty-state">No recent transactions.</div>',
            unsafe_allow_html = True,
        )
        return

    rows = []

    for _, row in df.iterrows():
        category = html.escape(str(row["Category"]))
        description = html.escape(str(row.get("Description") or ""))
        is_income = row["Transaction Type"] == "Income"
        amount_class = "income" if is_income else "expense"
        sign = "+" if is_income else "-"
        amount = float(row["Amount"])
        sub_parts = []

        account_name = row.get("Account")

        if description:
            sub_parts.append(description)

        if isinstance(account_name, str) and account_name.strip():
            sub_parts.append(account_name)

        sub_parts.append(format_date(row["Date"]))
        sub_text = " · ".join(sub_parts)

        rows.append(
            f'<div class="ft-tx-row">'
            f'<div class="ft-tx-icon">{material_icon(category_icon(row["Category"]))}</div>'
            f'<div class="ft-tx-main">'
            f'<div class="ft-tx-title">{category}</div>'
            f'<div class="ft-tx-sub">{sub_text}</div>'
            f'</div>'
            f'<div class="ft-tx-amount {amount_class}">{sign}{format_currency(amount)}</div>'
            f'</div>'
        )

    st.markdown(
        f'<div class="ft-tx-list">{"".join(rows)}</div>',
        unsafe_allow_html = True,
    )


def insights_list(insights):
    rows = []

    for insight in insights:
        tone = insight.get("tone", "neutral")
        rows.append(
            f'<div class="ft-insight-row ft-insight-{tone}">'
            f'<div class="ft-insight-icon">{material_icon(insight["icon"])}</div>'
            f'<div class="ft-insight-main">'
            f'<div class="ft-insight-title">{html.escape(insight["title"])}</div>'
            f'<div class="ft-insight-text">{html.escape(insight["text"])}</div>'
            f'</div>'
            f'</div>'
        )

    st.markdown(
        f'<div class="ft-insight-list">{"".join(rows)}</div>',
        unsafe_allow_html = True,
    )


def sidebar_brand():
    with st.container(key = "sidebar_brand"):
        st.markdown(
            f"""
            <div class="ft-brand">
                <div class="ft-brand-mark">{material_icon("savings")}</div>
                <div>
                    <div class="ft-brand-name">FinTrack</div>
                    <div class="ft-brand-sub">Personal Finance</div>
                </div>
            </div>
            """,
            unsafe_allow_html = True,
        )


def sidebar_account(on_logout):
    with st.container(key = "sidebar_account"):
        st.markdown(
            f"""
            <div class="ft-account">
                <div class="ft-account-avatar">{material_icon("person")}</div>
                <div>
                    <div class="ft-account-name">Daryl Ho</div>
                    <div class="ft-account-sub">Single User</div>
                </div>
            </div>
            """,
            unsafe_allow_html = True,
        )
        st.button(
            "Log Out",
            icon                = ":material/logout:",
            key                 = "logout_button",
            on_click            = on_logout,
            use_container_width = True,
        )
