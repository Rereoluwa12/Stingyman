"""Monthly budget: set a limit, track utilisation and compare budget with actual spending."""

from datetime import date

import pandas as pd
import streamlit as st

from components import charts, ui
from config import BUDGET_WARNING_THRESHOLD, CURRENCY
from database import get_all_budgets, get_budget, get_transactions, set_budget
from services import finance


def show_budget():
    ui.page_header("Budget", "Set a monthly spending limit and see how you are tracking.",
                   eyebrow="Planning")

    df = get_transactions()
    budgets = get_all_budgets()
    today = date.today()
    current = finance.month_key(today)
    next_month = str(pd.Period(current, freq="M") + 1)

    # Offer the current and next month, plus any month that has data or a budget.
    months = sorted(
        {current, next_month} | set(df["month"].dropna()) | set(budgets["month"]),
        reverse=True,
    )
    month = st.selectbox("Month", months, index=months.index(current),
                         format_func=finance.month_label, width=260)

    budget = get_budget(month)
    spent = finance.month_expenses(df, month)
    status = finance.budget_status(budget, spent, month, today)

    form_col, status_col = st.columns([1, 2], gap="large")
    with form_col:
        _budget_form(month, budget)
    with status_col:
        _budget_status(status, month)

    breakdown = finance.category_breakdown(df, month)
    if not breakdown.empty:
        ui.section_title("Spending by category", f"Each category's share of {finance.month_label(month)}"
                         + (" and of your budget" if budget > 0 else ""))
        _category_table(breakdown, budget)

    _budget_history(df, budgets)


def _budget_form(month, budget):
    ui.section_title("Spending limit", finance.month_label(month))
    with st.form(f"budget_form_{month}"):
        amount = st.number_input(f"Monthly limit ({CURRENCY})", min_value=0.0,
                                 value=float(budget), step=1000.0, format="%.2f")
        st.caption("Set to 0 to remove the budget for this month.")
        if st.form_submit_button("Save budget", type="primary", width="stretch"):
            set_budget(month, amount)
            ui.flash(f"Budget for {finance.month_label(month)} saved" if amount
                     else f"Budget for {finance.month_label(month)} removed")
            st.rerun()


def _budget_status(status, month):
    ui.section_title("Progress")
    if status.level == "unset":
        ui.stat_row([ui.stat_card("Spent", finance.format_money(status.spent))])
        ui.status_banner("No budget is set for this month. Enter a limit to start tracking.")
        return

    remaining_label = "Remaining" if status.remaining >= 0 else "Over budget"
    ui.stat_row([
        ui.stat_card("Budget", finance.format_money(status.budget)),
        ui.stat_card("Spent", finance.format_money(status.spent)),
        ui.stat_card(remaining_label, finance.format_money(abs(status.remaining)), highlight=True),
        ui.stat_card("Used", finance.format_percent(status.utilisation)),
    ], per_row=2)
    ui.progress_bar(status.utilisation, status.level, BUDGET_WARNING_THRESHOLD)

    if status.level == "over":
        ui.status_banner(f"You have exceeded your budget by {finance.format_money(-status.remaining)}.",
                         "negative")
    elif status.level == "warning":
        ui.status_banner(f"Careful: you have used {status.utilisation:.0%} of your budget. "
                         f"{finance.format_money(status.remaining)} is left.", "warning")
    else:
        ui.status_banner(f"On track: {finance.format_money(status.remaining)} left to spend.",
                         "positive")

    if status.days_left:
        day_word = "day" if status.days_left == 1 else "days"
        ui.status_banner(
            f"{status.days_left} {day_word} left in {finance.month_label(month)}. To stay within "
            f"budget, keep spending to about {finance.format_money(status.daily_allowance)} a day.")


def _category_table(breakdown, budget):
    table = pd.DataFrame({
        "Category": breakdown["category"],
        "Spent": breakdown["amount"],
        "Share of spending": breakdown["share"],
    })
    formats = {"Spent": finance.format_money, "Share of spending": finance.format_percent}
    if budget > 0:
        table["Share of budget"] = breakdown["amount"] / budget
        formats["Share of budget"] = finance.format_percent
    st.dataframe(table.style.format(formats), hide_index=True, width="stretch")


def _budget_history(df, budgets):
    """Budget against actual spending for every month that has a budget."""
    budgets = budgets[budgets["budget"] > 0]
    if budgets.empty:
        return

    summary = finance.monthly_summary(df)[["month", "expenses"]]
    history = budgets.merge(summary, on="month", how="left").fillna({"expenses": 0.0})
    history["difference"] = history["budget"] - history["expenses"]

    ui.section_title("Budget vs actual", "Spending against the limit you set each month")
    ui.show_chart(charts.budget_vs_actual(history.tail(12)))

    with st.expander("Show as table"):
        table = pd.DataFrame({
            "Month": history["month"].map(finance.month_label),
            "Budget": history["budget"],
            "Spent": history["expenses"],
            "Under / over": history["difference"],
            "Used": history["expenses"] / history["budget"],
        }).iloc[::-1]
        st.dataframe(table.style.format({
            "Budget": finance.format_money, "Spent": finance.format_money,
            "Under / over": lambda value: finance.format_money(value, signed=True),
            "Used": finance.format_percent,
        }), hide_index=True, width="stretch")
