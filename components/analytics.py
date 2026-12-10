
from datetime import date
from database import initialize_budget_table, set_budget, get_budget

import streamlit as st
import pandas as pd
import plotly.express as px
from database import get_transactions


def show_analytics():

    st.title("Financial Analytics")
    st.caption("Understand your spending patterns over time.")

    df = get_transactions()

    if df.empty:
        st.info("Add transactions to generate financial analytics.")
        return

    df["transaction_date"] = pd.to_datetime(df["transaction_date"])
    df["month"] = df["transaction_date"].dt.to_period("M").astype(str)

    income_df = df[df["transaction_type"] == "Income"]
    expense_df = df[df["transaction_type"] == "Expense"]

    # MONTHLY SUMMARY
    monthly_income = income_df.groupby("month")["amount"].sum()
    monthly_expenses = expense_df.groupby("month")["amount"].sum()

    monthly = pd.DataFrame({
        "Income": monthly_income,
        "Expenses": monthly_expenses
    }).fillna(0).reset_index()

    st.subheader("Monthly Income vs Expenses")

    fig = px.bar(
        monthly,
        x="month",
        y=["Income", "Expenses"],
        barmode="group",
        color_discrete_sequence=["#641E35", "#C98D91"],
        labels={
            "month": "Month",
            "value": "Amount (₦)",
            "variable": "Transaction Type"
        }
    )

    fig.update_layout(
        paper_bgcolor="#F7F1E8",
        plot_bgcolor="#F7F1E8",
        font_color="#292526"
    )

    st.plotly_chart(fig, use_container_width=True)

    # CATEGORY ANALYSIS
    st.divider()
    st.subheader("Expense Categories")

    if expense_df.empty:
        st.info("No expenses available for analysis.")
    else:
        category_summary = (
            expense_df.groupby("category")["amount"]
            .sum()
            .reset_index()
        )

        fig = px.bar(
            category_summary,
            x="category",
            y="amount",
            color_discrete_sequence=["#641E35"],
            labels={
                "category": "Category",
                "amount": "Total Spending (₦)"
            }
        )

        fig.update_layout(
            paper_bgcolor="#F7F1E8",
            plot_bgcolor="#F7F1E8",
            font_color="#292526"
        )

        st.plotly_chart(fig, use_container_width=True)

def show_budget():

    initialize_budget_table()

    st.title("Monthly Budget")
    st.caption("Set a spending limit and monitor your expenses.")

    current_month = date.today().strftime("%Y-%m")

    budget = get_budget(current_month)

    new_budget = st.number_input(
        "Monthly spending limit (₦)",
        min_value=0.0,
        value=float(budget),
        step=1000.0
    )

    if st.button("Save Budget"):
        set_budget(current_month, new_budget)
        st.success("Budget saved successfully!")
        st.rerun()

    df = get_transactions()

    if not df.empty:
        df["month"] = pd.to_datetime(
            df["transaction_date"]
        ).dt.strftime("%Y-%m")

        monthly_expenses = df[
            (df["transaction_type"] == "Expense") &
            (df["month"] == current_month)
        ]["amount"].sum()
    else:
        monthly_expenses = 0

    st.divider()
    st.subheader("Budget Progress")

    if budget > 0:
        remaining = budget - monthly_expenses
        percentage = monthly_expenses / budget

        st.metric(
            "Amount Spent",
            f"₦{monthly_expenses:,.2f}"
        )

        st.progress(min(percentage, 1.0))

        if remaining >= 0:
            st.success(f"₦{remaining:,.2f} remaining this month.")
        else:
            st.warning(
                f"You have exceeded your budget by ₦{abs(remaining):,.2f}."
            )

    else:
        st.info("Set a monthly budget to start tracking your spending.")
