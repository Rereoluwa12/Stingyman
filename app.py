"""
Stingyman — personal finance tracker.

Entry point: sets up the page, loads the theme and routes to the selected
page. Run with:  python -m streamlit run app.py
"""

from pathlib import Path

import streamlit as st

from components.analytics import show_analytics
from components.budget import show_budget
from components.dashboard import show_dashboard
from components.transactions import show_add_transaction, show_transactions
from components.ui import load_css, show_flash
from database import DatabaseError, initialize_database, is_demo_database

st.set_page_config(
    page_title="Stingyman",
    page_icon=str(Path(__file__).resolve().parent / "assets" / "favicon.svg"),
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGES = {
    "Dashboard": show_dashboard,
    "Transactions": show_transactions,
    "Add Transaction": show_add_transaction,
    "Analytics": show_analytics,
    "Budget": show_budget,
}

# Short names for links such as http://localhost:8501/?page=analytics
PAGE_LINKS = {
    "dashboard": "Dashboard",
    "transactions": "Transactions",
    "add": "Add Transaction",
    "analytics": "Analytics",
    "budget": "Budget",
}

load_css()

# On the first load of a session, open the page named in the URL (if any).
if "nav" not in st.session_state:
    requested = PAGE_LINKS.get(str(st.query_params.get("page", "")).lower())
    if requested:
        st.session_state["nav"] = requested

try:
    initialize_database()
except DatabaseError as error:
    st.error(f"Stingyman could not open its database. {error}")
    st.stop()


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown(
        '<div class="sm-brand"><div class="sm-brand-name">Stingyman</div>'
        '<div class="sm-brand-tag">Personal finance</div></div>'
        '<div class="sm-nav-label">Menu</div>',
        unsafe_allow_html=True,
    )

    # Other pages can jump here by setting st.session_state["nav"] before a rerun.
    page = st.radio("Navigation", list(PAGES), key="nav", label_visibility="collapsed")

    demo_badge = '<div class="sm-demo-badge">Demo data</div><br>' if is_demo_database() else ""
    st.markdown(
        f'<div class="sm-sidebar-footer">{demo_badge}'
        '<strong>Spend with intent.</strong><br>Every naira, accounted for.</div>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Page routing
# ---------------------------------------------------------------------------

show_flash()

try:
    PAGES[page]()
except DatabaseError as error:
    st.error(f"Something went wrong while talking to the database. {error}")
