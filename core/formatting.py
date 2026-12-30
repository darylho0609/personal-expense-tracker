"""Shared formatting helpers for FinTrack."""

from datetime import date, datetime

import pandas as pd


def format_currency(amount, masked=False):
    if masked:
        return "RM ***"

    if amount is None or pd.isna(amount):
        amount = 0

    return f"RM {float(amount):,.2f}"


def format_date(value, fmt="%d %b %Y"):
    if value is None or pd.isna(value):
        return "-"

    if isinstance(value, (date, datetime, pd.Timestamp)):
        return pd.to_datetime(value).strftime(fmt)

    return str(value)


def format_percent(value, decimals=1):
    if value is None or pd.isna(value):
        return "N/A"

    return f"{float(value):.{decimals}f}%"


def format_delta_percent(value, decimals=1):
    if value is None or pd.isna(value):
        return None

    sign = "+" if value > 0 else ""
    return f"{sign}{float(value):.{decimals}f}%"
