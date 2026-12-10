"""Dashboard: balance, this month at a glance, insights and recent activity."""

from datetime import date

import streamlit as st

from components import charts, ui
from database import get_budget, get_transactions
from services import finance


def show_dashboard():
    today = date.today()
    month = finance.month_key(today)
    month_name = finance.month_label(month)

    ui.page_header("Overview", "Here is where your money stands today.",
                   eyebrow=today.strftime("%A, %d %B %Y"))

    df = get_transactions()
    if df.empty:
        ui.empty_state("No transactions yet",
                       "Add your first income or expense and your overview will appear here.")
        st.button("Add a transaction", type="primary",
                  on_click=ui.go_to, args=("Add Transaction",))
        return

    totals = finance.calculate_totals(df)
    summary = finance.monthly_summary(df)
    comparison = finance.compare_months(summary, month)
    this_month = comparison["current"]
    budget = get_budget(month)
    status = finance.budget_status(budget, this_month["expenses"], month, today)
    previous_name = finance.month_label(finance.previous_month(month)).split()[0]

    # --- Summary cards ----------------------------------------------------
    income_note, income_tone = ui.change_note(comparison["change"]["income"], previous_name)
    expense_note, expense_tone = ui.change_note(
        comparison["change"]["expenses"], previous_name, higher_is_good=False)
    if status.level == "unset":
        budget_value, budget_note, budget_tone = "Not set", "Set one on the Budget page", "neutral"
    else:
        budget_value = finance.format_percent(status.utilisation)
        budget_note = (f"{finance.format_money(status.remaining)} left" if status.remaining >= 0
                       else f"{finance.format_money(-status.remaining)} over")
        budget_tone = {"over": "negative", "warning": "warning"}.get(status.level, "positive")

    ui.stat_row([
        ui.stat_card("Available balance", finance.format_money(totals["balance"]),
                     f"{finance.format_money(totals['income'])} in · "
                     f"{finance.format_money(totals['expenses'])} out", highlight=True),
        ui.stat_card(f"Income · {month_name.split()[0]}",
                     finance.format_money(this_month["income"]), income_note, income_tone),
        ui.stat_card(f"Spending · {month_name.split()[0]}",
                     finance.format_money(this_month["expenses"]), expense_note, expense_tone),
        ui.stat_card("Budget used", budget_value, budget_note, budget_tone),
    ])

    # --- Insights and spending breakdown ----------------------------------
    left, right = st.columns([1, 1], gap="large")
    with left:
        ui.section_title("Insights", f"What stands out in {month_name}")
        ui.insight_list(finance.generate_insights(df, budget, today))

    with right:
        breakdown = finance.category_breakdown(df, month)
        period_caption = f"Expenses by category, {month_name}"
        if breakdown.empty:
            breakdown = finance.category_breakdown(df)
            period_caption = "Expenses by category, all time"
        ui.section_title("Where your money goes", period_caption)
        if breakdown.empty:
            ui.empty_state("No expenses yet", "Spending by category will appear here.")
        else:
            ui.show_chart(charts.category_bars(breakdown.head(6)))

    # --- Recent activity ---------------------------------------------------
    ui.section_title("Recent activity", "Your five latest transactions")
    with st.container(key="panel_recent"):
        ui.transaction_list(df.head(5))
    st.button("View all transactions", on_click=ui.go_to, args=("Transactions",))
