"""Read-only transaction analytics for Dashboard and Financial Summary."""

from datetime import date

import pandas as pd

from database.transactions import get_transactions

TRANSACTION_COLUMNS = [
    "ID",
    "Transaction Type",
    "Category",
    "Amount",
    "Date",
    "Description",
    "Account ID",
    "Account",
]


def load_transactions_df():
    transactions = get_transactions()

    if transactions is None:
        return None

    df = pd.DataFrame.from_records(
        transactions,
        columns=TRANSACTION_COLUMNS,
    )

    if not df.empty:
        df["Date"] = pd.to_datetime(df["Date"])
        df["Amount"] = df["Amount"].astype(float)

    return df


def _month_bounds(today=None):
    today = pd.Timestamp(today or date.today()).normalize()
    start = today.replace(day=1)
    end = start + pd.DateOffset(months=1)
    previous_start = start - pd.DateOffset(months=1)
    return start, end, previous_start


def period_totals(df, start, end):
    subset = df[(df["Date"] >= start) & (df["Date"] < end)]

    income = float(
        subset.loc[subset["Transaction Type"] == "Income", "Amount"].sum()
    )
    expense = float(
        subset.loc[subset["Transaction Type"] == "Expense", "Amount"].sum()
    )
    savings = income - expense

    return {
        "income": income,
        "expense": expense,
        "net": savings,
        "savings_rate": (savings / income * 100) if income > 0 else None,
    }


def _percent_change(current, previous):
    if previous is None or previous <= 0:
        return None

    return (current - previous) / previous * 100


def dashboard_summary(df, today=None):
    start, end, previous_start = _month_bounds(today)

    current = period_totals(df, start, end)
    previous = period_totals(df, previous_start, start)

    month_label = start.strftime("%B %Y")
    today_ts = pd.Timestamp(today or date.today())
    previous_month_label = previous_start.strftime("%B %Y")

    return {
        "month_start": start,
        "month_end": end,
        "month_label": month_label,
        "previous_month_label": previous_month_label,
        "today": today_ts,
        **current,
        "income_delta": _percent_change(current["income"], previous["income"]),
        "expense_delta": _percent_change(current["expense"], previous["expense"]),
        "net_delta": _percent_change(current["net"], previous["net"]),
        "savings_delta": _percent_change(
            current["savings_rate"],
            previous["savings_rate"],
        )
        if current["savings_rate"] is not None
        and previous["savings_rate"] is not None
        else None,
    }


def monthly_totals(df):
    if df.empty:
        return pd.DataFrame(columns=["Month", "Income", "Expense", "MonthLabel"])

    work = df.copy()
    work["Month"] = work["Date"].dt.to_period("M")

    grouped = (
        work.groupby(["Month", "Transaction Type"])["Amount"]
        .sum()
        .unstack(fill_value=0)
    )

    for column in ("Income", "Expense"):
        if column not in grouped.columns:
            grouped[column] = 0.0

    grouped = grouped[["Income", "Expense"]].astype(float)
    grouped = grouped.reset_index().sort_values("Month")
    grouped["MonthLabel"] = grouped["Month"].dt.strftime("%b %Y")

    return grouped


def monthly_trend(df, periods=6, today=None):
    today = pd.Timestamp(today or date.today())
    period_index = pd.period_range(
        end=pd.Period(today, freq="M"),
        periods=periods,
        freq="M",
    )

    calendar = pd.DataFrame({"Month": period_index})
    totals = monthly_totals(df)

    merged = calendar.merge(totals, on="Month", how="left")

    for column in ("Income", "Expense"):
        merged[column] = merged[column].fillna(0.0).astype(float)

    merged["MonthLabel"] = merged["Month"].dt.strftime("%b %Y")

    return merged


def category_totals(df, start=None, end=None, max_categories=6):
    work = df[df["Transaction Type"] == "Expense"].copy()

    if start is not None:
        work = work[work["Date"] >= start]

    if end is not None:
        work = work[work["Date"] < end]

    if work.empty:
        return pd.DataFrame(columns=["Category", "Amount"])

    grouped = (
        work.groupby("Category")["Amount"]
        .sum()
        .sort_values(ascending=False)
        .reset_index()
    )

    if len(grouped) > max_categories:
        top = grouped.iloc[: max_categories - 1].copy()
        others_total = grouped.iloc[max_categories - 1 :]["Amount"].sum()
        others = pd.DataFrame(
            [{"Category": "Others", "Amount": others_total}]
        )
        grouped = pd.concat([top, others], ignore_index=True)

    return grouped


def recent_transactions(df, limit=5):
    if df.empty:
        return df.copy()

    return (
        df.sort_values(["Date", "ID"], ascending=[False, False])
        .head(limit)
        .copy()
    )


def build_insights(df, summary, category_df):
    insights = []

    if category_df.empty:
        insights.append({
            "title": "No spending yet",
            "text": "There are no expense transactions in this month.",
            "icon": "savings",
            "tone": "neutral",
        })
    else:
        top = category_df.iloc[0]
        insights.append({
            "title": "Top spending category",
            "text": f"{top['Category']} leads this month at RM {top['Amount']:,.2f}.",
            "icon": "pie_chart",
            "tone": "expense",
        })

    month_start = summary["month_start"]
    month_end = summary["month_end"]
    today = summary["today"]
    period_end = min(today, month_end - pd.Timedelta(days=1))
    days = max(1, (period_end - month_start).days + 1)
    average_daily = summary["expense"] / days

    insights.append({
        "title": "Average daily spending",
        "text": f"About RM {average_daily:,.2f} per day this month.",
        "icon": "calendar_today",
        "tone": "neutral",
    })

    if summary["savings_rate"] is None:
        insights.append({
            "title": "Savings rate unavailable",
            "text": "No income recorded this month, so a rate cannot be calculated.",
            "icon": "percent",
            "tone": "neutral",
        })
    else:
        rate = summary["savings_rate"]
        tone = "positive" if rate >= 20 else ("warning" if rate >= 0 else "negative")
        insights.append({
            "title": "Monthly savings rate",
            "text": f"You kept {rate:.1f}% of this month's income.",
            "icon": "savings",
            "tone": tone,
        })

    expense_delta = summary["expense_delta"]
    if expense_delta is None:
        insights.append({
            "title": "No comparison yet",
            "text": "There is no previous-month expense data to compare against.",
            "icon": "timeline",
            "tone": "neutral",
        })
    else:
        direction = "higher" if expense_delta > 0 else "lower"
        tone = "negative" if expense_delta > 0 else "positive"
        insights.append({
            "title": "Spending vs last month",
            "text": f"Expenses are {abs(expense_delta):.1f}% {direction} than last month.",
            "icon": "trending_up" if expense_delta > 0 else "trending_down",
            "tone": tone,
        })

    return insights
