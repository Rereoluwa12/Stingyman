"""Unit tests for services/finance.py. Run with:  python -m pytest"""

from datetime import date

import pandas as pd
import pytest

from services import finance


def make_df(rows):
    """Build a DataFrame shaped like database.get_transactions() output."""
    df = pd.DataFrame(rows, columns=["id", "transaction_type", "amount", "category",
                                     "description", "transaction_date"])
    df["transaction_date"] = pd.to_datetime(df["transaction_date"])
    df["month"] = df["transaction_date"].dt.strftime("%Y-%m")
    return df


@pytest.fixture
def sample():
    return make_df([
        (1, "Income", 100_000, "Salary", "October pay", "2026-10-01"),
        (2, "Expense", 30_000, "Food", "Groceries", "2026-10-05"),
        (3, "Expense", 10_000, "Transport", "Bus fare", "2026-10-20"),
        # November has no activity at all
        (4, "Income", 120_000, "Salary", "December pay", "2026-12-01"),
        (5, "Expense", 50_000, "Food", "Groceries", "2026-12-03"),
        (6, "Expense", 20_000, "Bills", "Electricity", "2026-12-08"),
    ])


def test_format_money():
    assert finance.format_money(1234.5) == "₦1,234.50"
    assert finance.format_money(-50) == "-₦50.00"
    assert finance.format_money(10, signed=True) == "+₦10.00"


def test_totals(sample):
    totals = finance.calculate_totals(sample)
    assert totals == {"income": 220_000, "expenses": 110_000, "balance": 110_000}


def test_totals_empty():
    assert finance.calculate_totals(make_df([]))["balance"] == 0


def test_monthly_summary_fills_gaps_and_accumulates(sample):
    summary = finance.monthly_summary(sample)
    assert list(summary["month"]) == ["2026-10", "2026-11", "2026-12"]
    november = summary.iloc[1]
    assert november["income"] == 0 and november["expenses"] == 0
    assert pd.isna(november["savings_rate"])  # no income -> no rate, not a crash
    assert list(summary["cumulative_balance"]) == [60_000, 60_000, 110_000]
    assert summary.iloc[0]["savings_rate"] == pytest.approx(0.6)


def test_monthly_summary_empty():
    assert finance.monthly_summary(make_df([])).empty


def test_compare_months_without_baseline(sample):
    comparison = finance.compare_months(finance.monthly_summary(sample), "2026-12")
    assert comparison["current"]["expenses"] == 70_000
    assert comparison["change"]["expenses"] is None  # November had nothing to compare with


def test_category_breakdown(sample):
    breakdown = finance.category_breakdown(sample, "2026-12")
    assert list(breakdown["category"]) == ["Food", "Bills"]
    assert breakdown["share"].sum() == pytest.approx(1.0)


def test_filters(sample):
    assert len(finance.filter_transactions(sample, search="GROC")) == 2
    assert len(finance.filter_transactions(sample, types=["Income"])) == 2
    assert len(finance.filter_transactions(sample, categories=["Food", "Bills"])) == 3
    assert len(finance.filter_transactions(sample, month="2026-10")) == 3
    in_range = finance.filter_transactions(
        sample, start_date=date(2026, 10, 5), end_date=date(2026, 12, 1))
    assert list(in_range["id"]) == [2, 3, 4]


def test_validation():
    today = date(2026, 12, 9)
    valid = finance.validate_transaction("Expense", 500, "Food", "Lunch", today, today)
    assert valid == []
    errors = finance.validate_transaction("Expense", None, "Salary", "", date(2027, 1, 1), today)
    assert len(errors) == 3  # missing amount, wrong category, future date
    assert finance.validate_transaction("Income", 0, "Salary", "", today, today)


def test_budget_status_levels():
    today = date(2026, 12, 10)
    assert finance.budget_status(0, 500, "2026-12", today).level == "unset"
    assert finance.budget_status(1000, 500, "2026-12", today).level == "on_track"
    assert finance.budget_status(1000, 850, "2026-12", today).level == "warning"
    over = finance.budget_status(1000, 1200, "2026-12", today)
    assert over.level == "over" and over.remaining == -200
    # 22 days left in December including the 10th; 500 left -> about 22.73 a day
    on_track = finance.budget_status(1000, 500, "2026-12", today)
    assert on_track.days_left == 22
    assert on_track.daily_allowance == pytest.approx(500 / 22)
    assert finance.budget_status(1000, 500, "2026-11", today).days_left is None


def test_insights_compare_same_point_last_month():
    df = make_df([
        (1, "Expense", 10_000, "Food", "", "2026-11-03"),
        (2, "Expense", 90_000, "Bills", "", "2026-11-25"),  # after day 9: excluded
        (3, "Expense", 15_000, "Food", "", "2026-12-04"),
        (4, "Income", 40_000, "Salary", "", "2026-12-01"),
    ])
    insights = {i.title: i for i in finance.generate_insights(df, budget=20_000, today=date(2026, 12, 9))}
    assert "50% higher" in insights["Compared with last month"].message
    assert insights["Compared with last month"].tone == "warning"
    assert "Food" in insights["Top category"].message
    assert "₦25,000.00" in insights["Income left"].message
    assert "75%" in insights["Budget"].message


def test_insights_empty():
    insights = finance.generate_insights(make_df([]))
    assert insights[0].title == "Getting started"


def test_csv_export(sample):
    text = finance.to_csv(sample).decode("utf-8-sig")
    assert text.splitlines()[0] == "ID,Date,Type,Category,Description,Amount"
    assert "2026-10-05,Expense,Food,Groceries,30000" in text
