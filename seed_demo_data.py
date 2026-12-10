"""
Create a demo database with six months of realistic sample transactions.

Your real data (stingyman.db) is never touched: the demo lives in demo.db.

Usage (PowerShell, from the project folder):
    python seed_demo_data.py              # create / refresh demo.db
    $env:STINGYMAN_DB = "demo.db"         # point the app at the demo
    python -m streamlit run app.py
    Remove-Item Env:STINGYMAN_DB          # switch back to your real data
"""

import random
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent
DEMO_DB = PROJECT_DIR / "demo.db"
REAL_DB = PROJECT_DIR / "stingyman.db"
MONTHS = 6

# (category, description, typical amount, times per month)
MONTHLY_EXPENSES = [
    ("Bills", "Electricity token", 18_000, 1),
    ("Bills", "Mobile data subscription", 8_500, 1),
    ("Food", "Groceries", 14_000, 4),
    ("Food", "Lunch on campus", 2_500, 8),
    ("Transport", "Ride to campus", 3_000, 6),
    ("Transport", "Fuel", 12_000, 1),
    ("Education", "Textbooks and printing", 9_000, 1),
    ("Entertainment", "Cinema with friends", 6_000, 1),
    ("Shopping", "Clothing", 15_000, 1),
    ("Health", "Pharmacy", 5_500, 1),
]
MONTHLY_INCOME = [
    ("Allowance", "Monthly allowance from home", 160_000),
    ("Business", "Freelance web design", 80_000),
]
MONTHLY_BUDGET = 180_000.0


def month_starts(today, count):
    first = pd.Period(today, freq="M")
    return [(first - offset).start_time.date() for offset in range(count - 1, -1, -1)]


def random_day(start, today, rng):
    period = pd.Period(start, freq="M")
    last = min(period.end_time.date(), today)
    return start + timedelta(days=rng.randint(0, (last - start).days))


def build_rows(today, rng):
    transactions, budgets = [], []
    for start in month_starts(today, MONTHS):
        # In the current (unfinished) month, only part of the month's spending has
        # happened yet, so keep each expense with the share of the month elapsed.
        period = pd.Period(start, freq="M")
        elapsed = min(1.0, ((today - start).days + 1) / period.days_in_month)

        for category, description, amount in MONTHLY_INCOME:
            if category == "Business" and rng.random() < 0.35:
                continue  # freelance work does not arrive every month
            day = start if category == "Allowance" else random_day(start, today, rng)
            transactions.append(("Income", round(amount * rng.uniform(0.8, 1.2), -2),
                                 category, description, day))
        for category, description, amount, times in MONTHLY_EXPENSES:
            for _ in range(times):
                if rng.random() > elapsed:
                    continue
                transactions.append(("Expense", round(amount * rng.uniform(0.7, 1.3), -2),
                                     category, description, random_day(start, today, rng)))
        budgets.append((start.strftime("%Y-%m"), MONTHLY_BUDGET))
    return transactions, budgets


def main():
    if DEMO_DB.resolve() == REAL_DB.resolve():  # defensive: never overwrite real data
        sys.exit("Refusing to write demo data into stingyman.db.")

    # Import here so the schema always matches the app's.
    import database
    database.DB_PATH = DEMO_DB
    database.initialize_database()

    rng = random.Random(42)  # fixed seed: the same demo data every time
    transactions, budgets = build_rows(date.today(), rng)

    with sqlite3.connect(DEMO_DB) as connection:
        connection.execute("DELETE FROM transactions")
        connection.execute("DELETE FROM budgets")
        connection.executemany(
            "INSERT INTO transactions (transaction_type, amount, category, description, "
            "transaction_date) VALUES (?, ?, ?, ?, ?)",
            [(t, a, c, d, str(day)) for t, a, c, d, day in transactions],
        )
        connection.executemany("INSERT INTO budgets (month, amount) VALUES (?, ?)", budgets)

    print(f"Demo database ready: {DEMO_DB}")
    print(f"  {len(transactions)} transactions and {len(budgets)} monthly budgets")
    print('Run it with:  $env:STINGYMAN_DB = "demo.db"; python -m streamlit run app.py')


if __name__ == "__main__":
    main()
