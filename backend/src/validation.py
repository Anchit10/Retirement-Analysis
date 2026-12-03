"""
Data validation functions for retirement analytics pipeline.
"""
import sqlite3
from pathlib import Path

import pandas as pd
import numpy as np


def check_nulls(conn):
    """
    Check for null values in critical columns across all tables.

    Args:
        conn: SQLite database connection

    Returns:
        dict: Table-wise null counts
    """
    null_report = {}

    tables = {
        'participants': ['participant_id', 'age', 'plan_id'],
        'accounts': ['account_id', 'participant_id', 'balance'],
        'contributions': ['contribution_id', 'participant_id', 'month'],
        'transactions': ['txn_id', 'participant_id', 'txn_date', 'amount']
    }

    for table, columns in tables.items():
        query = f"SELECT * FROM {table}"
        df = pd.read_sql_query(query, conn)

        null_counts = {}
        for col in columns:
            if col in df.columns:
                null_count = df[col].isnull().sum()
                if null_count > 0:
                    null_counts[col] = null_count

        if null_counts:
            null_report[table] = null_counts

    return null_report


def check_duplicates(conn):
    """
    Check for duplicate records based on primary keys.

    Args:
        conn: SQLite database connection

    Returns:
        dict: Table-wise duplicate counts
    """
    dup_report = {}

    checks = {
        'participants': 'participant_id',
        'accounts': 'account_id',
        'contributions': 'contribution_id',
        'transactions': 'txn_id'
    }

    for table, pk_col in checks.items():
        query = f"SELECT {pk_col}, COUNT(*) as cnt FROM {table} GROUP BY {pk_col} HAVING cnt > 1"
        df = pd.read_sql_query(query, conn)

        if len(df) > 0:
            dup_report[table] = len(df)

    return dup_report


def check_negative_amounts(conn):
    """
    Check for negative or zero amounts in contributions and transactions.

    Args:
        conn: SQLite database connection

    Returns:
        dict: Counts of invalid amounts
    """
    amount_report = {}

    # Check contributions
    query = "SELECT COUNT(*) as cnt FROM contributions WHERE amount IS NOT NULL AND amount <= 0"
    result = pd.read_sql_query(query, conn)
    if result['cnt'].iloc[0] > 0:
        amount_report['contributions_negative'] = int(result['cnt'].iloc[0])

    # Check transactions
    query = "SELECT COUNT(*) as cnt FROM transactions WHERE amount <= 0"
    result = pd.read_sql_query(query, conn)
    if result['cnt'].iloc[0] > 0:
        amount_report['transactions_negative'] = int(result['cnt'].iloc[0])

    return amount_report


def check_orphan_foreign_keys(conn):
    """
    Check for orphan foreign key references.

    Args:
        conn: SQLite database connection

    Returns:
        dict: Counts of orphan records
    """
    orphan_report = {}

    # Participants referencing non-existent plans
    query = """
        SELECT COUNT(*) as cnt
        FROM participants p
        LEFT JOIN plans pl ON p.plan_id = pl.plan_id
        WHERE pl.plan_id IS NULL
    """
    result = pd.read_sql_query(query, conn)
    if result['cnt'].iloc[0] > 0:
        orphan_report['participants_missing_plan'] = int(result['cnt'].iloc[0])

    # Accounts referencing non-existent participants
    query = """
        SELECT COUNT(*) as cnt
        FROM accounts a
        LEFT JOIN participants p ON a.participant_id = p.participant_id
        WHERE p.participant_id IS NULL
    """
    result = pd.read_sql_query(query, conn)
    if result['cnt'].iloc[0] > 0:
        orphan_report['accounts_missing_participant'] = int(result['cnt'].iloc[0])

    # Contributions referencing non-existent participants
    query = """
        SELECT COUNT(*) as cnt
        FROM contributions c
        LEFT JOIN participants p ON c.participant_id = p.participant_id
        WHERE p.participant_id IS NULL
    """
    result = pd.read_sql_query(query, conn)
    if result['cnt'].iloc[0] > 0:
        orphan_report['contributions_missing_participant'] = int(result['cnt'].iloc[0])

    return orphan_report


def check_invalid_dates(conn):
    """
    Check for invalid or future dates.

    Args:
        conn: SQLite database connection

    Returns:
        dict: Counts of invalid dates
    """
    date_report = {}

    # Check join_date in participants
    query = """
        SELECT COUNT(*) as cnt
        FROM participants
        WHERE join_date > date('now') OR join_date < '2000-01-01'
    """
    result = pd.read_sql_query(query, conn)
    if result['cnt'].iloc[0] > 0:
        date_report['participants_invalid_join_date'] = int(result['cnt'].iloc[0])

    # Check txn_date in transactions
    query = """
        SELECT COUNT(*) as cnt
        FROM transactions
        WHERE txn_date > date('now') OR txn_date < '2000-01-01'
    """
    result = pd.read_sql_query(query, conn)
    if result['cnt'].iloc[0] > 0:
        date_report['transactions_invalid_date'] = int(result['cnt'].iloc[0])

    return date_report


def run_all_validations(conn):
    """
    Run all validation checks and return combined report.

    Args:
        conn: SQLite database connection

    Returns:
        dict: Combined validation report
    """
    report = {
        'nulls': check_nulls(conn),
        'duplicates': check_duplicates(conn),
        'negative_amounts': check_negative_amounts(conn),
        'orphan_fks': check_orphan_foreign_keys(conn),
        'invalid_dates': check_invalid_dates(conn)
    }

    return report
