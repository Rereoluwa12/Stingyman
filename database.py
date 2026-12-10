
import sqlite3
import pandas as pd

DB_NAME = "stingyman.db"


def get_connection():
    return sqlite3.connect(DB_NAME)


def initialize_database():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_type TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            transaction_date TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()


def add_transaction(transaction_type, amount, category, description, transaction_date):
    connection = get_connection()

    connection.execute("""
        INSERT INTO transactions
        (transaction_type, amount, category, description, transaction_date)
        VALUES (?, ?, ?, ?, ?)
    """, (transaction_type, amount, category, description, str(transaction_date)))

    connection.commit()
    connection.close()


def get_transactions():
    connection = get_connection()

    df = pd.read_sql_query(
        "SELECT * FROM transactions ORDER BY transaction_date DESC, id DESC",
        connection
    )

    connection.close()
    return df


def delete_transaction(transaction_id):
    connection = get_connection()

    connection.execute(
        "DELETE FROM transactions WHERE id = ?",
        (transaction_id,)
    )

    connection.commit()
    connection.close()

def initialize_budget_table():
    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            month TEXT NOT NULL UNIQUE,
            amount REAL NOT NULL
        )
    """)

    connection.commit()
    connection.close()


def set_budget(month, amount):
    connection = get_connection()

    connection.execute("""
        INSERT INTO budgets (month, amount)
        VALUES (?, ?)
        ON CONFLICT(month)
        DO UPDATE SET amount = excluded.amount
    """, (month, amount))

    connection.commit()
    connection.close()


def get_budget(month):
    connection = get_connection()

    result = connection.execute(
        "SELECT amount FROM budgets WHERE month = ?",
        (month,)
    ).fetchone()

    connection.close()

    return result[0] if result else 0
