"""Transaction pages: add, search/filter/export history, edit and delete."""

from datetime import date

import pandas as pd
import streamlit as st

from components import ui
from components.transaction_form import transaction_form
from config import COLORS, INCOME, TRANSACTION_TYPES
from database import add_transaction, delete_transaction, get_transactions, update_transaction
from services import finance


# ---------------------------------------------------------------------------
# Add transaction
# ---------------------------------------------------------------------------

def show_add_transaction():
    ui.page_header("Add a transaction", "Record money coming in or going out.",
                   eyebrow="Transactions")

    # Changing the form key after a successful save gives the user a fresh, empty form.
    version = st.session_state.setdefault("add_form_version", 0)

    form_col, side_col = st.columns([3, 2], gap="large")
    with form_col:
        values = transaction_form(f"add_form_{version}")
        if values:
            add_transaction(**values)
            st.session_state["add_form_version"] = version + 1
            ui.flash(f"Saved: {values['transaction_type'].lower()} of "
                     f"{finance.format_money(values['amount'])}")
            st.rerun()

    with side_col:
        _month_snapshot()


def _month_snapshot():
    """Small 'this month so far' panel shown beside the add form."""
    df = get_transactions()
    month = finance.month_key(date.today())
    figures = finance.month_figures(finance.monthly_summary(df), month)
    ui.section_title("This month so far", finance.month_label(month))
    with st.container(key="panel_snapshot"):
        ui.stat_row([
            ui.stat_card("Income", finance.format_money(figures["income"])),
            ui.stat_card("Spent", finance.format_money(figures["expenses"])),
        ])
        recent = df.head(3)
        if not recent.empty:
            ui.section_title("Latest entries")
            ui.transaction_list(recent)


# ---------------------------------------------------------------------------
# History: search, filters, export, edit, delete
# ---------------------------------------------------------------------------

def show_transactions():
    ui.page_header("Transactions", "Search, filter, export and manage your records.",
                   eyebrow="History")

    df = get_transactions()
    if df.empty:
        ui.empty_state("No transactions yet", "Transactions you add will be listed here.")
        st.button("Add a transaction", type="primary",
                  on_click=ui.go_to, args=("Add Transaction",))
        return

    filters = _filter_controls(df)
    filtered = finance.filter_transactions(df, **filters)
    totals = finance.calculate_totals(filtered)

    count = len(filtered)
    ui.stat_row([
        ui.stat_card("Transactions", f"{count:,}", "matching your filters"),
        ui.stat_card("Income", finance.format_money(totals["income"])),
        ui.stat_card("Expenses", finance.format_money(totals["expenses"])),
        ui.stat_card("Net", finance.format_money(totals["balance"]), highlight=True),
    ])

    heading_col, export_col = st.columns([3, 1], vertical_alignment="bottom")
    with heading_col:
        ui.section_title("Records", "Select a row to edit or delete it.")
    with export_col:
        st.download_button(
            "Export CSV",
            data=finance.to_csv(filtered),
            file_name=f"stingyman-transactions-{date.today():%Y-%m-%d}.csv",
            mime="text/csv",
            disabled=filtered.empty,
            width="stretch",
        )

    if filtered.empty:
        ui.empty_state("No matching transactions", "Try a different search or clear some filters.")
        return

    selected_id = _transaction_table(filtered, filters)
    if selected_id is None:
        return

    record = df.loc[df["id"] == selected_id].iloc[0]
    _manage_transaction(record)


def _filter_controls(df):
    """Search box and filters. Returns keyword arguments for filter_transactions()."""
    with st.container(key="panel_filters"):
        search_col, type_col, category_col = st.columns([2, 1, 1.4])
        search = search_col.text_input("Search descriptions", placeholder="e.g. rent, groceries")
        types = type_col.multiselect("Type", TRANSACTION_TYPES, placeholder="All types")

        available = df if not types else df[df["transaction_type"].isin(types)]
        categories = category_col.multiselect(
            "Category", sorted(available["category"].unique()), placeholder="All categories")

        period_col, value_col, _ = st.columns([1, 2, 1.4])
        period = period_col.selectbox("Period", ["All time", "Month", "Date range"])

        month = start_date = end_date = None
        if period == "Month":
            months = sorted(df["month"].dropna().unique(), reverse=True)
            month = value_col.selectbox("Month", months, format_func=finance.month_label)
        elif period == "Date range":
            first_day = df["transaction_date"].min().date()
            chosen = value_col.date_input(
                "From – to", value=(first_day, date.today()), format="DD/MM/YYYY")
            # While the user is still picking, the widget returns a single date.
            if isinstance(chosen, (tuple, list)):
                start_date = chosen[0] if len(chosen) > 0 else None
                end_date = chosen[1] if len(chosen) > 1 else None

    return {"search": search, "types": types, "categories": categories,
            "start_date": start_date, "end_date": end_date, "month": month}


def _transaction_table(filtered, filters):
    """Show the records table and return the id of the selected row, if any."""
    display = pd.DataFrame({
        "Date": filtered["transaction_date"].dt.date,
        "Description": filtered["description"].replace("", "—"),
        "Category": filtered["category"],
        "Type": filtered["transaction_type"],
        # Signed amount so income and expenses read differently and still sort numerically.
        "Amount": filtered.apply(
            lambda row: row["amount"] if row["transaction_type"] == INCOME else -row["amount"],
            axis=1),
    }).reset_index(drop=True)

    styled = (
        display.style
        .format({"Amount": lambda value: finance.format_money(value, signed=True),
                 "Date": lambda value: value.strftime("%d %b %Y") if pd.notna(value) else "–"})
        .map(lambda value: f"color: {COLORS['positive']}" if value > 0 else "",
             subset=["Amount"])
    )

    # The key includes the filters and an edit counter, so the selection is cleared
    # whenever the rows change; otherwise a stale row number could point at a
    # different transaction.
    table_key = f"tx_table_{st.session_state.get('table_version', 0)}_{hash(str(filters))}"
    event = st.dataframe(
        styled,
        key=table_key,
        hide_index=True,
        width="stretch",
        height=min(38 * len(display) + 40, 460),
        on_select="rerun",
        selection_mode="single-row",
    )

    rows = event.selection.rows if event and event.selection else []
    if not rows:
        return None
    return int(filtered.iloc[rows[0]]["id"])


def _reset_table_selection():
    st.session_state["table_version"] = st.session_state.get("table_version", 0) + 1


def _manage_transaction(record):
    """Edit form and delete button for the selected transaction."""
    transaction_id = int(record["id"])
    label = record["description"] or record["category"]
    ui.section_title(f"Edit transaction #{transaction_id}",
                     f"{label} · {finance.format_money(record['amount'])}")

    defaults = {
        "transaction_type": record["transaction_type"],
        "amount": float(record["amount"]),
        "category": record["category"],
        "description": record["description"],
        "transaction_date": (record["transaction_date"].date()
                             if pd.notna(record["transaction_date"]) else date.today()),
    }
    values = transaction_form(f"edit_form_{transaction_id}", defaults, "Save changes")
    if values:
        update_transaction(transaction_id, **values)
        _reset_table_selection()
        ui.flash(f"Transaction #{transaction_id} updated")
        st.rerun()

    if st.button("Delete this transaction", key=f"delete_{transaction_id}"):
        _confirm_delete(transaction_id, label, float(record["amount"]))


@st.dialog("Delete transaction")
def _confirm_delete(transaction_id, label, amount):
    st.write(f"Delete **{label}** ({finance.format_money(amount)})? This cannot be undone.")
    cancel_col, delete_col = st.columns(2)
    if cancel_col.button("Cancel", width="stretch"):
        st.rerun()
    if delete_col.button("Delete", type="primary", width="stretch"):
        delete_transaction(transaction_id)
        _reset_table_selection()
        ui.flash(f"Transaction #{transaction_id} deleted")
        st.rerun()
