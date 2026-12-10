# Stingyman

**A personal finance tracker for recording income and expenses, managing a monthly budget and understanding where your money goes.**

Stingyman is a local-first web application built with Python and Streamlit. All data is stored in a SQLite database on your own machine; nothing is sent anywhere.

![Stingyman overview dashboard](docs/screenshots/dashboard.png)

---

## Screenshots

*All screenshots use the generated demo data (see [Try it with demo data](#try-it-with-demo-data)).*

**Analytics:** monthly income, expenses and savings compared with the previous month

![Analytics page](docs/screenshots/analytics.png)

**Budget:** utilisation, an 80% warning mark, a daily allowance and budget vs actual spending

![Budget page](docs/screenshots/budget.png)

**Transactions:** search, filters, live totals and CSV export; select a row to edit or delete it

![Transactions page](docs/screenshots/transactions.png)

**Add a transaction:** validated form with categories that match the transaction type

![Add transaction page](docs/screenshots/add.png)

---

## Features

| Area | What it does |
|---|---|
| **Overview dashboard** | Available balance, this month's income and spending with change against last month, budget usage, automatic insights, spending by category and recent activity. |
| **Transactions** | Add, **edit** and delete income and expenses. Input is validated: amounts must be positive, categories must match the transaction type and dates cannot be in the future. Deleting asks for confirmation. |
| **Search and filtering** | Search descriptions and filter by type, category, month or a custom date range, with live totals for the filtered results. |
| **CSV export** | Download the currently filtered transactions as a CSV file that opens cleanly in Excel. |
| **Analytics** | Monthly income, expenses, net savings and savings rate, each compared with the previous month. Charts for income vs expenses, net savings, the running balance and category spending, plus a monthly figures table. |
| **Budgets** | Set a spending limit for any month. See the amount spent, the amount remaining, the percentage used, a progress bar with an 80% warning mark, a daily spending allowance for the rest of the month, a category breakdown and a budget-vs-actual history. |
| **Financial insights** | Plain-language observations: total spending this month, the top spending category, spending compared with the *same point* of last month, income left after expenses and budget status. |

## Tech stack

- **Python 3.10+**
- **Streamlit**: user interface
- **SQLite**: local persistent storage (Python standard library)
- **pandas**: data processing and aggregation
- **Plotly**: interactive charts
- **pytest**: unit tests

## Project structure

```
Stingyman/
├── app.py                    # Entry point: page setup, sidebar navigation, routing
├── config.py                 # Categories, currency, colour palette, thresholds
├── database.py               # All SQL: transactions and budgets (data-access layer)
├── services/
│   └── finance.py            # Pure business logic: totals, monthly summaries,
│                             #   filtering, validation, budgets, insights, CSV
├── components/
│   ├── ui.py                 # Shared UI pieces: headers, cards, banners, chart theme
│   ├── charts.py             # Plotly chart builders
│   ├── transaction_form.py   # Shared add/edit form with validation
│   ├── dashboard.py          # Overview page
│   ├── transactions.py       # Add, history, search, export, edit, delete
│   ├── analytics.py          # Monthly analytics page
│   └── budget.py             # Budget page
├── assets/
│   ├── style.css             # Burgundy & Ivory theme
│   └── favicon.svg
├── .streamlit/config.toml    # Base Streamlit theme
├── docs/screenshots/         # Images used in this README
├── seed_demo_data.py         # Builds demo.db with six months of sample data
├── tests/                    # pytest suite for the finance logic and database layer
├── requirements.txt
└── requirements-dev.txt
```

### Design decisions

- **Layered architecture.** Pages never run SQL themselves; they call `database.py`. All calculations live in `services/finance.py`, which has no Streamlit code, so it can be unit-tested directly.
- **Safe database access.** Every query runs inside a context manager that commits on success, rolls back on error and always closes the connection.
- **A stable database location.** The database path is resolved relative to the project folder, so the app finds the same data no matter which directory it is launched from. The `STINGYMAN_DB` environment variable can point it at another file (used for the demo).
- **Fair month-on-month comparisons.** Insights compare spending up to today's date with the same days of the previous month, so a half-finished month is not compared with a complete one.

## Getting started (Windows / PowerShell)

```powershell
git clone <your-repo-url> Stingyman
cd Stingyman
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m streamlit run app.py
```

The app opens at <http://localhost:8501>. The database (`stingyman.db`) is created automatically on first run.

Each page can also be opened directly with a link, for example `http://localhost:8501/?page=analytics` (pages: `dashboard`, `transactions`, `add`, `analytics`, `budget`).

> If PowerShell blocks `Activate.ps1`, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

### Try it with demo data

```powershell
python seed_demo_data.py
$env:STINGYMAN_DB = "demo.db"
python -m streamlit run app.py
```

The sidebar shows a **Demo data** badge while the demo database is in use. To switch back to your own data, close the app and run `Remove-Item Env:STINGYMAN_DB` (or open a new terminal). Your real `stingyman.db` is never modified by the demo script.

### Run the tests

```powershell
pip install -r requirements-dev.txt
python -m pytest
```

## Database schema

```sql
transactions (id INTEGER PRIMARY KEY, transaction_type TEXT, amount REAL,
              category TEXT, description TEXT, transaction_date TEXT)  -- 'YYYY-MM-DD'
budgets      (id INTEGER PRIMARY KEY, month TEXT UNIQUE, amount REAL)  -- 'YYYY-MM'
```

## Possible future improvements

- Per-category budgets
- Recurring transactions (e.g. monthly rent)
- Importing bank statements from CSV
- User accounts for multi-user hosting
