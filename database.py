"""
Data-access layer for Stingyman.

Every SQL statement in the application lives in this module, so the
interface code never talks to SQLite directly. The schema is unchanged
from the original version, so existing databases keep working as they are.
"""

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

import pandas as pd

# The database lives next to this file, no matter which folder the app is
# started from. (The original relative path created a new, empty database
# whenever Streamlit was launched from a different directory.)
# Set the STINGYMAN_DB environment variable to point at another file,
# e.g. the demo database created by seed_demo_data.py.
DEFAULT_DB_PATH = Path(__file__).resolve().parent / "stingyman.db"
DB_PATH = Path(os.environ.get("STINGYMAN_DB", DEFAULT_DB_PATH)).resolve()


class DatabaseError(Exception):
    """Raised when a database operation fails, with a user-friendly message."""


@contextmanager
def get_connection():
    """
    Open a connection, commit on success, roll back on failure and always
    close it. Using `with get_connection() as connection:` guarantees no
    connection is left open, even if a query raises an exception.
    """
    connection = sqlite3.connect(DB_PATH)
    try:
        yield connection
        connection.commit()
    except (sqlite3.Error, pd.errors.DatabaseError) as error:
        connection.rollback()
        raise DatabaseError(f"Database error: {error}") from error
    finally:
        connection.close()


def is_demo_database():
    """True when the app is running against a database other than the default."""
    return DB_PATH != DEFAULT_DB_PATH.resolve()


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

def initialize_database():
    """Create both tables if they do not exist yet. Existing data is untouched."""
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_type TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                description TEXT,
                transaction_date TEXT NOT NULL
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                month TEXT NOT NULL UNIQUE,
                amount REAL NOT NULL
            )
        """)


# ---------------------------------------------------------------------------
# Transactions
# ---------------------------------------------------------------------------

def add_transaction(transaction_type, amount, category, description, transaction_date):
    """Insert a transaction and return its new id."""
    with get_connection() as connection:
        cursor = connection.execute("""
            INSERT INTO transactions
            (transaction_type, amount, category, description, transaction_date)
            VALUES (?, ?, ?, ?, ?)
        """, (transaction_type, float(amount), category, description, str(transaction_date)))
        return cursor.lastrowid


def update_transaction(transaction_id, transaction_type, amount, category,
                       description, transaction_date):
    """Update an existing transaction. Returns True if a row was changed."""
    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE transactions
            SET transaction_type = ?, amount = ?, category = ?,
                description = ?, transaction_date = ?
            WHERE id = ?
        """, (transaction_type, float(amount), category, description,
              str(transaction_date), int(transaction_id)))
        return cursor.rowcount > 0


def delete_transaction(transaction_id):
    """Delete a transaction. Returns True if a row was removed."""
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM transactions WHERE id = ?", (int(transaction_id),)
        )
        return cursor.rowcount > 0


def get_transactions():
    """
    Return every transaction as a DataFrame, newest first.

    Dates are parsed into real datetimes and a `month` column ("YYYY-MM") is
    added, so every page can group by month without repeating that work.
    Rows whose date cannot be parsed are kept, with a missing date.
    """
    with get_connection() as connection:
        df = pd.read_sql_query(
            "SELECT * FROM transactions ORDER BY transaction_date DESC, id DESC",
            connection,
        )

    df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)
    df["description"] = df["description"].fillna("").astype(str)
    df["month"] = df["transaction_date"].dt.strftime("%Y-%m")
    return df


# ---------------------------------------------------------------------------
# Budgets
# ---------------------------------------------------------------------------

def set_budget(month, amount):
    """Create or replace the budget for a month ("YYYY-MM")."""
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO budgets (month, amount)
            VALUES (?, ?)
            ON CONFLICT(month)
            DO UPDATE SET amount = excluded.amount
        """, (month, float(amount)))


def get_budget(month):
    """Return the budget for a month, or 0 if none has been set."""
    with get_connection() as connection:
        result = connection.execute(
            "SELECT amount FROM budgets WHERE month = ?", (month,)
        ).fetchone()
    return float(result[0]) if result else 0.0


def get_all_budgets():
    """Return every saved budget as a DataFrame with `month` and `budget` columns."""
    with get_connection() as connection:
        return pd.read_sql_query(
            "SELECT month, amount AS budget FROM budgets ORDER BY month",
            connection,
        )
