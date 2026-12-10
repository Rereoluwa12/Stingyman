

import streamlit as st
from pathlib import Path

from database import initialize_database, initialize_budget_table
from components.dashboard import show_dashboard
from components.transactions import show_add_transaction, show_transactions
from components.analytics import show_analytics, show_budget


# PAGE CONFIGURATION
st.set_page_config(
    page_title="Stingyman",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)


# INITIALIZE DATABASE
initialize_database()
initialize_budget_table()


# LOAD CUSTOM CSS
css_file = Path("assets/style.css")

if css_file.exists():
    with open(css_file, "r", encoding="utf-8") as file:
        st.markdown(
            f"<style>{file.read()}</style>",
            unsafe_allow_html=True
        )


# SIDEBAR
with st.sidebar:
    st.markdown("# STINGYMAN")
    st.caption("PERSONAL FINANCE MANAGER")

    st.divider()

    page = st.radio(
        "NAVIGATION",
        [
            "Dashboard",
            "Transactions",
            "Add Transaction",
            "Analytics",
            "Budget"
        ]
    )

    st.divider()

    st.caption("Take control of your money.")


# PAGE ROUTING
if page == "Dashboard":
    show_dashboard()

elif page == "Transactions":
    show_transactions()

elif page == "Add Transaction":
    show_add_transaction()

elif page == "Analytics":
    show_analytics()

elif page == "Budget":
    show_budget()
