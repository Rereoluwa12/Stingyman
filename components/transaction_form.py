"""
The income/expense form, shared by the Add and Edit screens.

Bug fix from the original version: the transaction type selector now sits
*outside* the st.form. Widgets inside a form do not rerun the script when
they change, so the old form kept showing income categories after the user
switched to "Expense" (and could save mismatched categories).
"""

from datetime import date

import streamlit as st

from config import CATEGORIES_BY_TYPE, CURRENCY, EXPENSE, MAX_DESCRIPTION_LENGTH, TRANSACTION_TYPES
from services.finance import validate_transaction


def transaction_form(key, defaults=None, submit_label="Save transaction"):
    """
    Draw the form. Returns a dict of clean, validated values when the user
    submits valid data, otherwise None (validation errors are shown inline).

    `defaults` pre-fills the form for editing; `key` must be unique per form
    so Streamlit keeps each form's widget state separate.
    """
    defaults = defaults or {}
    default_type = defaults.get("transaction_type", EXPENSE)

    transaction_type = st.segmented_control(
        "Transaction type", TRANSACTION_TYPES, default=default_type, key=f"{key}_type",
    ) or default_type  # segmented controls can be deselected; fall back to the default

    categories = list(CATEGORIES_BY_TYPE[transaction_type])

    with st.form(key, border=True):
        amount_col, category_col = st.columns(2)
        amount = amount_col.number_input(
            f"Amount ({CURRENCY})",
            min_value=0.0,
            value=defaults.get("amount"),  # None leaves the field empty (no accidental ₦0.01)
            step=500.0,
            format="%.2f",
            placeholder="0.00",
        )

        default_category = defaults.get("category")
        category_index = categories.index(default_category) if default_category in categories else 0
        category = category_col.selectbox("Category", categories, index=category_index,
                                          key=f"{key}_category_{transaction_type}")

        description_col, date_col = st.columns([2, 1])
        description = description_col.text_input(
            "Description",
            value=defaults.get("description", ""),
            max_chars=MAX_DESCRIPTION_LENGTH,
            placeholder="e.g. Weekly groceries at the market",
        )
        transaction_date = date_col.date_input(
            "Date",
            value=defaults.get("transaction_date", date.today()),
            max_value=date.today(),
            format="DD/MM/YYYY",
        )

        submitted = st.form_submit_button(submit_label, type="primary")

    if not submitted:
        return None

    description = (description or "").strip()
    errors = validate_transaction(transaction_type, amount, category, description, transaction_date)
    if errors:
        for error in errors:
            st.error(error)
        return None

    return {
        "transaction_type": transaction_type,
        "amount": round(float(amount), 2),
        "category": category,
        "description": description,
        "transaction_date": transaction_date,
    }
