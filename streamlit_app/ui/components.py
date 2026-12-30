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


def category_icon(category):
    key = str(category).strip().lower()
    return CATEGORY_ICONS.get(key, "category")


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

        if description:
            sub_parts.append(description)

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
