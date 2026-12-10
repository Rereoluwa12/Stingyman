"""
Application-wide constants for Stingyman.

Keeping categories, currency and colours in one place means every page
(and the tests) agree on the same values, and changing one of them is a
single edit.
"""

APP_NAME = "Stingyman"
CURRENCY = "₦"

INCOME = "Income"
EXPENSE = "Expense"
TRANSACTION_TYPES = [INCOME, EXPENSE]

INCOME_CATEGORIES = ["Salary", "Business", "Allowance", "Gift", "Other"]
EXPENSE_CATEGORIES = [
    "Food", "Transport", "Education", "Shopping",
    "Bills", "Entertainment", "Health", "Other",
]
CATEGORIES_BY_TYPE = {
    INCOME: INCOME_CATEGORIES,
    EXPENSE: EXPENSE_CATEGORIES,
}

MAX_DESCRIPTION_LENGTH = 120
MAX_AMOUNT = 1_000_000_000  # sanity cap to catch typos such as an extra few zeros

# Budget utilisation at which the app starts warning the user (80%).
BUDGET_WARNING_THRESHOLD = 0.8

# Burgundy & Ivory palette (shared by CSS-in-Python snippets and Plotly charts).
COLORS = {
    "burgundy": "#641E35",
    "burgundy_dark": "#4A1527",
    "ivory": "#F7F1E8",
    "paper": "#FFFDF9",
    "rose": "#C98D91",
    "rose_light": "#EBD5D3",
    "charcoal": "#292526",
    "muted": "#6F6567",
    "border": "#E6DACB",
    "grid": "#EDE4D8",
    "positive": "#3F6B4E",
    "warning": "#9A6A1F",
}
