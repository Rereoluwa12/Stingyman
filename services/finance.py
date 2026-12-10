"""
Financial calculations for Stingyman.

Everything here is plain Python/pandas with no Streamlit code, so it can be
unit-tested on its own (see tests/test_finance.py) and reused by any page.
Functions take the DataFrame produced by database.get_transactions().
"""

import calendar
from dataclasses import dataclass
from datetime import date

import pandas as pd

from config import (
    BUDGET_WARNING_THRESHOLD, CATEGORIES_BY_TYPE, CURRENCY, EXPENSE, INCOME,
    MAX_AMOUNT, MAX_DESCRIPTION_LENGTH, TRANSACTION_TYPES,
)

SUMMARY_COLUMNS = ["month", "income", "expenses", "savings", "savings_rate", "cumulative_balance"]


# ---------------------------------------------------------------------------
# Formatting and date helpers
# ---------------------------------------------------------------------------

def format_money(amount, signed=False):
    """Format a number as naira, e.g. 1234.5 -> '₦1,234.50' (or '+₦1,234.50')."""
    amount = float(amount or 0)
    if amount < 0:
        sign = "-"
    elif signed and amount > 0:
        sign = "+"
    else:
        sign = ""
    return f"{sign}{CURRENCY}{abs(amount):,.2f}"


def format_percent(value, signed=False):
    """Format a ratio as a percentage, e.g. 0.125 -> '12.5%'."""
    if value is None or pd.isna(value):
        return "–"
    return f"{value:+.1%}" if signed else f"{value:.1%}"


def month_key(day):
    """date(2026, 12, 9) -> '2026-12'."""
    return day.strftime("%Y-%m")


def month_label(month):
    """'2026-12' -> 'December 2026'."""
    return pd.Period(month, freq="M").strftime("%B %Y")


def previous_month(month):
    """'2026-01' -> '2025-12'."""
    return str(pd.Period(month, freq="M") - 1)


def days_in_month(month):
    period = pd.Period(month, freq="M")
    return calendar.monthrange(period.year, period.month)[1]


def percent_change(current, previous):
    """Relative change from previous to current, or None when there is no baseline."""
    if not previous:
        return None
    return (current - previous) / previous


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_transaction(transaction_type, amount, category, description,
                         transaction_date, today=None):
    """
    Check a transaction before it is saved.

    Returns a list of human-readable error messages; an empty list means
    the transaction is valid.
    """
    today = today or date.today()
    errors = []

    if transaction_type not in TRANSACTION_TYPES:
        errors.append("Choose whether this is income or an expense.")

    if amount is None:
        errors.append("Enter an amount.")
    elif amount <= 0:
        errors.append("The amount must be greater than zero.")
    elif amount > MAX_AMOUNT:
        errors.append(f"The amount looks too large. The maximum is {format_money(MAX_AMOUNT)}.")

    valid_categories = CATEGORIES_BY_TYPE.get(transaction_type, [])
    if category not in valid_categories:
        errors.append("Choose a category that matches the transaction type.")

    if description and len(description.strip()) > MAX_DESCRIPTION_LENGTH:
        errors.append(f"Keep the description under {MAX_DESCRIPTION_LENGTH} characters.")

    if transaction_date is None:
        errors.append("Choose a transaction date.")
    elif transaction_date > today:
        errors.append("The transaction date cannot be in the future.")

    return errors


# ---------------------------------------------------------------------------
# Totals, monthly summaries and breakdowns
# ---------------------------------------------------------------------------

def _total(df, transaction_type):
    return float(df.loc[df["transaction_type"] == transaction_type, "amount"].sum())


def calculate_totals(df):
    """Total income, total expenses and the balance between them."""
    income = _total(df, INCOME)
    expenses = _total(df, EXPENSE)
    return {"income": income, "expenses": expenses, "balance": income - expenses}


def monthly_summary(df):
    """
    One row per month from the first to the last transaction, including
    months with no activity (so trend lines do not skip gaps).

    Columns: month, income, expenses, savings (income - expenses),
    savings_rate (savings / income, NaN when there is no income) and
    cumulative_balance (running total of savings).
    """
    dated = df.dropna(subset=["transaction_date"])
    if dated.empty:
        return pd.DataFrame(columns=SUMMARY_COLUMNS)

    totals = dated.pivot_table(
        index="month", columns="transaction_type", values="amount",
        aggfunc="sum", fill_value=0,
    )
    all_months = pd.period_range(dated["month"].min(), dated["month"].max(), freq="M")
    totals = totals.reindex(all_months.strftime("%Y-%m"), fill_value=0)

    summary = pd.DataFrame({
        "month": totals.index,
        "income": totals.get(INCOME, 0.0),
        "expenses": totals.get(EXPENSE, 0.0),
    }).reset_index(drop=True)
    summary[["income", "expenses"]] = summary[["income", "expenses"]].astype(float)
    summary["savings"] = summary["income"] - summary["expenses"]
    summary["savings_rate"] = summary["savings"] / summary["income"].where(summary["income"] > 0)
    summary["cumulative_balance"] = summary["savings"].cumsum()
    return summary


def month_figures(summary, month):
    """Income, expenses and savings for one month (zeros if it has no data)."""
    row = summary.loc[summary["month"] == month]
    if row.empty:
        return {"income": 0.0, "expenses": 0.0, "savings": 0.0, "savings_rate": None}
    row = row.iloc[0]
    rate = row["savings_rate"]
    return {
        "income": float(row["income"]),
        "expenses": float(row["expenses"]),
        "savings": float(row["savings"]),
        "savings_rate": None if pd.isna(rate) else float(rate),
    }


def compare_months(summary, month):
    """
    Figures for `month` and the month before it, plus the percentage change
    of each figure (None when the previous month has no value to compare to).
    """
    current = month_figures(summary, month)
    previous = month_figures(summary, previous_month(month))
    changes = {
        key: percent_change(current[key], previous[key])
        for key in ("income", "expenses", "savings")
    }
    return {"current": current, "previous": previous, "change": changes}


def category_breakdown(df, month=None, transaction_type=EXPENSE):
    """Total per category (largest first) with each category's share of the total."""
    subset = df[df["transaction_type"] == transaction_type]
    if month:
        subset = subset[subset["month"] == month]
    if subset.empty:
        return pd.DataFrame(columns=["category", "amount", "share"])

    breakdown = (
        subset.groupby("category", as_index=False)["amount"].sum()
        .sort_values("amount", ascending=False, ignore_index=True)
    )
    breakdown["share"] = breakdown["amount"] / breakdown["amount"].sum()
    return breakdown


def month_expenses(df, month, up_to_day=None):
    """Total expenses in a month, optionally only up to a given day of the month."""
    subset = df[(df["transaction_type"] == EXPENSE) & (df["month"] == month)]
    if up_to_day is not None:
        subset = subset[subset["transaction_date"].dt.day <= up_to_day]
    return float(subset["amount"].sum())


# ---------------------------------------------------------------------------
# Search and filtering
# ---------------------------------------------------------------------------

def filter_transactions(df, search="", types=None, categories=None,
                        start_date=None, end_date=None, month=None):
    """
    Apply the transaction-history filters. Every argument is optional;
    empty values mean "don't filter on this".
    """
    result = df
    if search and search.strip():
        result = result[result["description"].str.contains(
            search.strip(), case=False, regex=False, na=False
        )]
    if types:
        result = result[result["transaction_type"].isin(types)]
    if categories:
        result = result[result["category"].isin(categories)]
    if start_date:
        result = result[result["transaction_date"] >= pd.Timestamp(start_date)]
    if end_date:
        result = result[result["transaction_date"] <= pd.Timestamp(end_date)]
    if month:
        result = result[result["month"] == month]
    return result


def to_csv(df):
    """Transaction history as CSV bytes, with readable column names."""
    export = pd.DataFrame({
        "ID": df["id"],
        "Date": df["transaction_date"].dt.strftime("%Y-%m-%d"),
        "Type": df["transaction_type"],
        "Category": df["category"],
        "Description": df["description"],
        "Amount": df["amount"].round(2),
    })
    # utf-8-sig adds a byte-order mark so Excel opens the file with the right encoding.
    return export.to_csv(index=False).encode("utf-8-sig")


# ---------------------------------------------------------------------------
# Budgets
# ---------------------------------------------------------------------------

@dataclass
class BudgetStatus:
    budget: float
    spent: float
    remaining: float
    utilisation: float | None   # spent / budget, None when no budget is set
    level: str                  # "unset", "on_track", "warning" or "over"
    days_left: int | None       # only for the current month (includes today)
    daily_allowance: float | None


def budget_status(budget, spent, month, today=None):
    """Work out how a month's spending compares with its budget."""
    today = today or date.today()
    budget = float(budget or 0)
    spent = float(spent or 0)
    remaining = budget - spent

    if budget <= 0:
        return BudgetStatus(budget, spent, remaining, None, "unset", None, None)

    utilisation = spent / budget
    if utilisation > 1:
        level = "over"
    elif utilisation >= BUDGET_WARNING_THRESHOLD:
        level = "warning"
    else:
        level = "on_track"

    days_left = daily_allowance = None
    if month == month_key(today):
        days_left = days_in_month(month) - today.day + 1
        daily_allowance = max(remaining, 0) / days_left

    return BudgetStatus(budget, spent, remaining, utilisation, level, days_left, daily_allowance)


# ---------------------------------------------------------------------------
# Insights
# ---------------------------------------------------------------------------

@dataclass
class Insight:
    title: str
    message: str
    tone: str = "neutral"  # "neutral", "positive" or "warning"


def generate_insights(df, budget=0.0, today=None):
    """
    Plain-language observations about the current month.

    Spending is compared with the *same point* of the previous month
    (e.g. 1–9 December against 1–9 November), because comparing a
    half-finished month with a complete one would always look like a drop.
    """
    today = today or date.today()
    month = month_key(today)
    label = month_label(month)
    insights = []

    if df.empty:
        return [Insight("Getting started", "Record your first transaction to see insights here.")]

    this_month = df[df["month"] == month]
    expenses = this_month[this_month["transaction_type"] == EXPENSE]
    spent = float(expenses["amount"].sum())
    income = _total(this_month, INCOME)

    # 1. Total spending this month
    if spent > 0:
        count = len(expenses)
        noun = "transaction" if count == 1 else "transactions"
        insights.append(Insight(
            "Spending this month",
            f"You have spent {format_money(spent)} so far in {label}, across {count} {noun}.",
        ))
    else:
        insights.append(Insight("Spending this month", f"No expenses recorded yet for {label}."))

    # 2. Highest spending category (this month, or all time if nothing this month)
    breakdown = category_breakdown(df, month if spent > 0 else None)
    if not breakdown.empty:
        top = breakdown.iloc[0]
        period = "this month" if spent > 0 else "overall"
        insights.append(Insight(
            "Top category",
            f"{top['category']} is your highest spending category {period} at "
            f"{format_money(top['amount'])}, {top['share']:.0%} of your spending.",
        ))

    # 3. Change compared with the same point last month
    last_month = previous_month(month)
    comparable_day = min(today.day, days_in_month(last_month))
    previous_spent = month_expenses(df, last_month, up_to_day=comparable_day)
    current_spent = month_expenses(df, month, up_to_day=today.day)
    change = percent_change(current_spent, previous_spent)
    last_label = month_label(last_month).split()[0]
    if change is None:
        insights.append(Insight(
            "Compared with last month",
            f"There is no spending recorded for the same period in {last_label}, "
            "so there is nothing to compare yet.",
        ))
    elif abs(change) < 0.005:
        insights.append(Insight(
            "Compared with last month",
            f"Your spending is level with the same point in {last_label} "
            f"({format_money(current_spent)}).",
        ))
    else:
        direction = "higher" if change > 0 else "lower"
        insights.append(Insight(
            "Compared with last month",
            f"Your spending is {abs(change):.0%} {direction} than at this point in "
            f"{last_label} ({format_money(current_spent)} against {format_money(previous_spent)}).",
            "warning" if change > 0 else "positive",
        ))

    # 4. Income left after expenses
    if income > 0:
        left = income - spent
        if left >= 0:
            insights.append(Insight(
                "Income left",
                f"{format_money(left)} of this month's income remains after expenses "
                f"({left / income:.0%} of what you earned).",
                "positive",
            ))
        else:
            insights.append(Insight(
                "Income left",
                f"This month's expenses are {format_money(-left)} more than this month's income.",
                "warning",
            ))
    elif spent > 0:
        insights.append(Insight(
            "Income left",
            "You have not recorded any income this month, so all spending is coming from savings.",
            "warning",
        ))

    # 5. Budget utilisation
    status = budget_status(budget, spent, month, today)
    if status.level != "unset":
        if status.level == "over":
            text = (f"You are {format_money(-status.remaining)} over your {label} budget "
                    f"({status.utilisation:.0%} used).")
        else:
            text = (f"You have used {status.utilisation:.0%} of your {label} budget, "
                    f"leaving {format_money(status.remaining)}.")
        tone = {"over": "warning", "warning": "warning"}.get(status.level, "positive")
        insights.append(Insight("Budget", text, tone))

    return insights
