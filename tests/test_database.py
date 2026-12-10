"""Tests for database.py against a temporary database (your real data is never used)."""

import pytest

import database


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    database.initialize_database()


def test_add_update_delete_cycle():
    new_id = database.add_transaction("Expense", 2500, "Food", "Lunch", "2026-12-01")
    df = database.get_transactions()
    assert len(df) == 1 and df.iloc[0]["month"] == "2026-12"

    assert database.update_transaction(new_id, "Expense", 3000, "Transport", "Bus", "2026-12-02")
    row = database.get_transactions().iloc[0]
    assert (row["amount"], row["category"], row["description"]) == (3000, "Transport", "Bus")

    assert database.delete_transaction(new_id)
    assert database.get_transactions().empty


def test_update_missing_row_returns_false():
    assert not database.update_transaction(999, "Income", 1, "Gift", "", "2026-12-01")


def test_budgets_upsert():
    assert database.get_budget("2026-12") == 0
    database.set_budget("2026-12", 50_000)
    database.set_budget("2026-12", 60_000)  # replaces, does not duplicate
    assert database.get_budget("2026-12") == 60_000
    assert len(database.get_all_budgets()) == 1


def test_initialize_is_safe_to_repeat():
    database.add_transaction("Income", 100, "Gift", "", "2026-12-01")
    database.initialize_database()
    assert len(database.get_transactions()) == 1
