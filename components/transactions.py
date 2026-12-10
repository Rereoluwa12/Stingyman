
import streamlit as st
from datetime import date
from database import add_transaction, get_transactions, delete_transaction


def show_add_transaction():

    st.title("Add Transaction")
    st.caption("Record your income and expenses.")

    with st.form("transaction_form"):

        transaction_type = st.selectbox(
            "Transaction Type",
            ["Income", "Expense"]
        )

        amount = st.number_input(
            "Amount (₦)",
            min_value=0.01,
            step=100.0
        )

        if transaction_type == "Income":
            categories = [
                "Salary", "Business", "Allowance", "Gift", "Other"
            ]
        else:
            categories = [
                "Food", "Transport", "Education", "Shopping",
                "Bills", "Entertainment", "Health", "Other"
            ]

        category = st.selectbox("Category", categories)

        description = st.text_input(
            "Description",
            placeholder="What was this transaction for?"
        )

        transaction_date = st.date_input(
            "Transaction Date",
            value=date.today()
        )

        submitted = st.form_submit_button(
            "Save Transaction",
            use_container_width=True
        )

        if submitted:
            add_transaction(
                transaction_type,
                amount,
                category,
                description,
                transaction_date
            )

            st.success("Transaction saved successfully!")


def show_transactions():

    st.title("Transaction History")
    st.caption("View, filter and manage your financial records.")

    df = get_transactions()

    if df.empty:
        st.info("No transactions recorded yet.")
        return

    categories = ["All"] + sorted(df["category"].unique().tolist())

    selected_category = st.selectbox(
        "Filter by category",
        categories
    )

    if selected_category != "All":
        df = df[df["category"] == selected_category]

    st.dataframe(
        df.drop(columns=["id"]),
        use_container_width=True,
        hide_index=True
    )

    st.divider()
    st.subheader("Delete Transaction")

    if not df.empty:
        options = {
            f"#{row.id} | {row.transaction_type} | ₦{row.amount:,.2f} | {row.category}": row.id
            for row in df.itertuples()
        }

        selected = st.selectbox(
            "Choose a transaction",
            list(options.keys())
        )

        if st.button("Delete Selected Transaction"):
            delete_transaction(options[selected])
            st.success("Transaction deleted.")
            st.rerun()
