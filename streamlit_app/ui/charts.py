"""Altair charts styled with FinTrack theme tokens."""

import altair as alt
import pandas as pd

from streamlit_app.ui.themes import get_theme


def _theme():
    return get_theme("midnight")


def _apply_theme(chart):
    theme = _theme()
    chart_tokens = theme["chart"]
    colors = theme["colors"]

    return (
        chart
        .configure(background = "transparent")
        .configure_view(strokeWidth = 0)
        .configure_axis(
            grid          = True,
            gridColor     = chart_tokens["grid"],
            gridOpacity   = 1,
            domain        = False,
            ticks         = False,
            labelColor    = chart_tokens["axis"],
            titleColor    = chart_tokens["axis"],
            labelFontSize = 11,
            titleFontSize = 12,
        )
        .configure_legend(
            orient     = "top",
            labelColor = colors["text_muted"],
            titleColor = colors["text_muted"],
            labelFontSize = 11,
            titleFontSize = 11,
        )
        .configure_text(color = colors["text"])
        .configure_title(color = colors["text"])
    )


def monthly_trend_chart(trend_df, height=320):
    theme = _theme()
    colors = theme["chart"]

    month_order = trend_df["MonthLabel"].tolist()

    chart_data = trend_df.melt(
        id_vars     = ["Month", "MonthLabel"],
        value_vars = ["Income", "Expense"],
        var_name    = "Type",
        value_name  = "Amount",
    )

    chart_data["Amount Display"] = chart_data["Amount"].apply(
        lambda value: f"RM {float(value):,.2f}"
    )

    chart = alt.Chart(chart_data).mark_line(
        interpolate = "monotone",
        strokeWidth = 2.5,
        point = alt.OverlayMarkDef(
            filled  = True,
            size    = 70,
            opacity = 1,
        ),
    ).encode(
        x = alt.X(
            "MonthLabel:N",
            title = None,
            sort  = month_order,
            axis  = alt.Axis(labelAngle = 0, labelLimit = 100),
        ),
        y = alt.Y(
            "Amount:Q",
            title = "Amount (RM)",
            axis  = alt.Axis(format = ",.0f"),
        ),
        color = alt.Color(
            "Type:N",
            title = None,
            scale = alt.Scale(
                domain = ["Income", "Expense"],
                range  = [colors["income"], colors["expense"]],
            ),
        ),
        tooltip = [
            alt.Tooltip("MonthLabel:N",     title = "Month"),
            alt.Tooltip("Amount Display:N", title = "Amount"),
            alt.Tooltip("Type:N",           title = "Type"),
        ],
    ).properties(height = height)

    return _apply_theme(chart)


def category_donut_chart(category_df, height=320):
    if category_df.empty:
        return None

    theme = _theme()
    colors = theme["chart"]
    categories = category_df["Category"].tolist()
    palette = colors["category"]
    color_range = [
        palette[index % len(palette)] for index in range(len(categories))
    ]

    chart_data = category_df.copy()
    chart_data["Amount Display"] = chart_data["Amount"].apply(
        lambda value: f"RM {float(value):,.2f}"
    )

    chart = alt.Chart(chart_data).mark_arc(
        innerRadius = 68,
        outerRadius = 104,
        cornerRadius = 4,
        padAngle    = 0.02,
    ).encode(
        theta = alt.Theta("Amount:Q", title = "Expense"),
        color = alt.Color(
            "Category:N",
            title = None,
            scale = alt.Scale(domain = categories, range = color_range),
            legend = alt.Legend(
                orient  = "bottom",
                columns = 2,
                symbolType = "circle",
            ),
        ),
        tooltip = [
            alt.Tooltip("Category:N",        title = "Category"),
            alt.Tooltip("Amount Display:N", title = "Amount"),
        ],
    ).properties(height = height)

    return _apply_theme(chart)


def financial_summary_chart(monthly_summary, chart_type, height=380):
    theme = _theme()
    colors = theme["chart"]

    month_order = monthly_summary["MonthLabel"].tolist()

    chart_data = monthly_summary.melt(
        id_vars     = ["Month", "MonthLabel"],
        value_vars = ["Income", "Expense"],
        var_name    = "Type",
        value_name  = "Amount",
    )

    chart_data["Amount Display"] = chart_data["Amount"].apply(
        lambda value: f"RM {float(value):,.2f}"
    )

    chart = alt.Chart(chart_data).mark_bar(
        cornerRadiusTopLeft  = 5,
        cornerRadiusTopRight = 5,
    ).encode(
        x = alt.X(
            "MonthLabel:N",
            title = None,
            sort  = month_order,
            axis  = alt.Axis(labelAngle = 0, labelLimit = 100),
        ),
        y = alt.Y(
            "Amount:Q",
            title = "Amount (RM)",
            stack = None if chart_type == "Grouped" else "zero",
            axis  = alt.Axis(format = ",.0f"),
        ),
        xOffset = alt.XOffset("Type:N")
        if chart_type == "Grouped"
        else alt.value(0),
        color = alt.Color(
            "Type:N",
            title = None,
            scale = alt.Scale(
                domain = ["Income", "Expense"],
                range  = [colors["income"], colors["expense"]],
            ),
        ),
        tooltip = [
            alt.Tooltip("MonthLabel:N",     title = "Month"),
            alt.Tooltip("Amount Display:N", title = "Amount"),
            alt.Tooltip("Type:N",           title = "Type"),
        ],
    ).properties(height = height)

    return _apply_theme(chart)
