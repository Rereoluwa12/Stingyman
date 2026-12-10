"""Analytics: monthly income, expenses, savings, balance trend and comparisons."""

from datetime import date

import pandas as pd
import streamlit as st

from components import charts, ui
from database import get_transactions
from services import finance


def show_analytics():
    ui.page_header("Analytics", "How your income, spending and savings change month to month.",
                   eyebrow="Insights")

    df = get_transactions()
    summary = finance.monthly_summary(df)
    if summary.empty:
        ui.empty_state("Nothing to analyse yet",
                       "Add a few transactions and your monthly trends will appear here.")
        return

    # Default to the current month when it has data, otherwise the latest month.
    months = list(summary["month"])[::-1]
    current = finance.month_key(date.today())
    month = st.selectbox("Month", months, index=months.index(current) if current in months else 0,
                         format_func=finance.month_label, width=260)

    comparison = finance.compare_months(summary, month)
    figures, change = comparison["current"], comparison["change"]
    previous_name = finance.month_label(finance.previous_month(month)).split()[0]

    income_note, income_tone = ui.change_note(change["income"], previous_name)
    expense_note, expense_tone = ui.change_note(change["expenses"], previous_name, higher_is_good=False)
    savings_note, savings_tone = ui.change_note(change["savings"], previous_name)
    if comparison["previous"]["savings"] < 0:
        # A percentage change from a negative base is misleading, so show the amount instead.
        difference = figures["savings"] - comparison["previous"]["savings"]
        savings_note = f"{finance.format_money(difference, signed=True)} vs {previous_name}"
        savings_tone = "positive" if difference >= 0 else "negative"

    ui.stat_row([
        ui.stat_card("Income", finance.format_money(figures["income"]), income_note, income_tone),
        ui.stat_card("Expenses", finance.format_money(figures["expenses"]), expense_note, expense_tone),
        ui.stat_card("Net savings", finance.format_money(figures["savings"]),
                     savings_note, savings_tone, highlight=True),
        ui.stat_card("Savings rate", finance.format_percent(figures["savings_rate"]),
                     "share of income kept" if figures["income"] else "no income this month"),
    ])

    recent = summary.tail(12)  # keep charts readable: at most a year of bars

    left, right = st.columns(2, gap="large")
    with left:
        ui.section_title("Income vs expenses", "Monthly totals")
        ui.show_chart(charts.income_vs_expenses(recent))
    with right:
        ui.section_title("Net savings", "Income minus expenses, per month")
        ui.show_chart(charts.monthly_savings(recent))

    left, right = st.columns(2, gap="large")
    with left:
        ui.section_title("Balance trend", "Running total of everything saved")
        ui.show_chart(charts.balance_trend(recent))
    with right:
        breakdown = finance.category_breakdown(df, month)
        ui.section_title("Spending by category", finance.month_label(month))
        if breakdown.empty:
            ui.empty_state("No expenses", f"Nothing was spent in {finance.month_label(month)}.")
        else:
            ui.show_chart(charts.category_bars(breakdown, height=320))

    ui.section_title("Monthly figures", "The numbers behind the charts, newest first")
    _monthly_table(summary)


def _monthly_table(summary):
    table = summary.iloc[::-1].copy()
    table["expense_change"] = summary["expenses"].pct_change().iloc[::-1].replace(
        [float("inf"), float("-inf")], pd.NA)
    table = pd.DataFrame({
        "Month": table["month"].map(finance.month_label),
        "Income": table["income"],
        "Expenses": table["expenses"],
        "Spending change": table["expense_change"],
        "Net savings": table["savings"],
        "Savings rate": table["savings_rate"],
        "Balance": table["cumulative_balance"],
    })
    money = lambda value: finance.format_money(value)  # noqa: E731
    styled = table.style.format({
        "Income": money, "Expenses": money, "Net savings": money, "Balance": money,
        "Savings rate": lambda value: finance.format_percent(value),
        "Spending change": lambda value: finance.format_percent(value, signed=True),
    })
    st.dataframe(styled, hide_index=True, width="stretch")
