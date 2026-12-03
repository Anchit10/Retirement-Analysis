"""
Unit tests for validation functions.
"""
import sqlite3
import tempfile
from pathlib import Path

import pandas as pd
import pytest

import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from validation import (
    check_nulls,
    check_duplicates,
    check_negative_amounts
)


@pytest.fixture
def test_db():
    """Create a temporary test database with sample data."""
    temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
    conn = sqlite3.connect(temp_db.name)

    # Create tables without PRIMARY KEY constraint on accounts for duplicate testing
    conn.execute("""
        CREATE TABLE participants (
            participant_id TEXT PRIMARY KEY,
            age INTEGER,
            plan_id INTEGER
        )
    """)

    conn.execute("""
        CREATE TABLE accounts (
            account_id TEXT,
            participant_id TEXT,
            balance REAL
        )
    """)

    conn.execute("""
        CREATE TABLE contributions (
            contribution_id INTEGER PRIMARY KEY,
            participant_id TEXT,
            month TEXT,
            amount REAL
        )
    """)

    conn.execute("""
        CREATE TABLE transactions (
            txn_id INTEGER PRIMARY KEY,
            participant_id TEXT,
            txn_date DATE,
            amount REAL
        )
    """)

    # Insert test data with intentional issues
    conn.execute("INSERT INTO participants VALUES ('P001', 45, 1)")
    conn.execute("INSERT INTO participants VALUES ('P002', NULL, 2)")  # Null age

    conn.execute("INSERT INTO accounts VALUES ('A001', 'P001', 10000)")
    conn.execute("INSERT INTO accounts VALUES ('A002', 'P002', NULL)")  # Null balance
    conn.execute("INSERT INTO accounts VALUES ('A001', 'P001', 5000)")  # Duplicate account_id

    conn.execute("INSERT INTO contributions VALUES (1, 'P001', '2024-01', 500)")
    conn.execute("INSERT INTO contributions VALUES (2, 'P001', '2024-02', -100)")  # Negative
    conn.execute("INSERT INTO contributions VALUES (3, 'P002', '2024-01', 300)")

    conn.execute("INSERT INTO transactions VALUES (1, 'P001', '2024-01-15', 1000)")
    conn.execute("INSERT INTO transactions VALUES (2, 'P002', '2024-02-20', -50)")  # Negative

    conn.commit()

    yield conn

    conn.close()
    Path(temp_db.name).unlink()


def test_check_nulls(test_db):
    """Test that null detection works correctly."""
    result = check_nulls(test_db)

    # Should find null in participants.age and accounts.balance
    assert 'participants' in result
    assert 'age' in result['participants']
    assert result['participants']['age'] == 1

    assert 'accounts' in result
    assert 'balance' in result['accounts']
    assert result['accounts']['balance'] == 1


def test_check_duplicates(test_db):
    """Test that duplicate detection works correctly."""
    result = check_duplicates(test_db)

    # Should find duplicate account_id (A001 appears twice)
    assert 'accounts' in result
    assert result['accounts'] == 1


def test_check_negative_amounts(test_db):
    """Test that negative amount detection works correctly."""
    result = check_negative_amounts(test_db)

    # Should find negative amounts in contributions and transactions
    assert 'contributions_negative' in result
    assert result['contributions_negative'] == 1

    assert 'transactions_negative' in result
    assert result['transactions_negative'] == 1
