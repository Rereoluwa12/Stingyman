
import streamlit as st
import pandas as pd
import plotly.express as px
from database import get_transactions


def show_dashboard():

    st.title("Financial Overview")
    st.caption("Welcome back. Here's how your money is looking.")

    df = get_transactions()

    if df.empty:
        income = 0
        expenses = 0
    else:
        income = df[df["transaction_type"] == "Income"]["amount"].sum()
        expenses = df[df["transaction_type"] == "Expense"]["amount"].sum()

    balance = income - expenses

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Income", f"₦{income:,.2f}")
    col2.metric("Total Expenses", f"₦{expenses:,.2f}")
    col3.metric("Available Balance", f"₦{balance:,.2f}")

    st.divider()

    st.subheader("Spending Breakdown")

    if not df.empty:

        expense_data = df[df["transaction_type"] == "Expense"]

        if not expense_data.empty:

            category_data = (
                expense_data.groupby("category")["amount"]
                .sum()
                .reset_index()
            )

            fig = px.pie(
                category_data,
                names="category",
                values="amount",
                hole=0.6,
                color_discrete_sequence=[
                    "#641E35",
                    "#C98D91",
                    "#A76D7B",
                    "#D8B7B2",
                    "#292526"
                ]
            )

            fig.update_layout(
                paper_bgcolor="#F7F1E8",
                plot_bgcolor="#F7F1E8",
                font_color="#292526",
                margin=dict(t=20, b=20, l=20, r=20)
            )

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("No expenses recorded yet.")

    else:
        st.info("Add your first transaction to see your spending breakdown.")

    st.divider()

    st.subheader("Recent Transactions")

    if not df.empty:

        recent = df.head(5).copy()

        recent["amount"] = recent.apply(
            lambda row: ("+" if row["transaction_type"] == "Income" else "-")
            + f"₦{row['amount']:,.2f}",
            axis=1
        )

        st.dataframe(
            recent[[
                "transaction_date",
                "description",
                "category",
                "transaction_type",
                "amount"
            ]],
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("Your recent transactions will appear here.")
