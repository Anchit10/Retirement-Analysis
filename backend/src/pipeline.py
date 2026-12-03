"""
ML pipeline for retirement analytics: validation, cleaning, feature engineering.
"""
import logging
import sqlite3
from pathlib import Path

import pandas as pd
import numpy as np

from validation import run_all_validations

BACKEND_DIR = Path(__file__).resolve().parents[1]
LOG_DIR = BACKEND_DIR / 'logs'
LOG_DIR.mkdir(exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / 'pipeline.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Paths
DB_PATH = BACKEND_DIR / 'data' / 'processed' / 'retirement.db'
OUTPUT_PATH = BACKEND_DIR / 'data' / 'processed' / 'features.csv'

# Timeline split to prevent data leakage
TRAIN_MONTHS = ['2024-12', '2025-01', '2025-02', '2025-03', '2025-04', '2025-05',
                '2025-06', '2025-07', '2025-08', '2025-09', '2025-10', '2025-11',
                '2026-01', '2026-02', '2026-03', '2026-04', '2026-05', '2026-06']
LABEL_MONTHS = ['2026-07', '2026-08', '2026-09', '2026-10', '2026-11', '2026-12']


def validate_data(conn):
    """
    Run validation checks and log results.

    Args:
        conn: SQLite database connection
    """
    logger.info("Starting data validation")

    report = run_all_validations(conn)

    # Log validation results
    for category, findings in report.items():
        if findings:
            logger.warning(f"Validation issues found in {category}: {findings}")
        else:
            logger.info(f"No issues found in {category}")

    return report


def clean_data(conn):
    """
    Clean data by handling duplicates, nulls, and invalid values.

    Args:
        conn: SQLite database connection
    """
    logger.info("Starting data cleaning")

    # Remove duplicate accounts (keep first occurrence)
    cursor = conn.cursor()
    cursor.execute("""
        DELETE FROM accounts
        WHERE rowid NOT IN (
            SELECT MIN(rowid)
            FROM accounts
            GROUP BY account_id
        )
    """)
    deleted_accounts = cursor.rowcount
    logger.info(f"Removed {deleted_accounts} duplicate accounts")

    # Remove contributions with null or negative amounts
    cursor.execute("""
        DELETE FROM contributions
        WHERE amount IS NULL OR amount <= 0
    """)
    deleted_contributions = cursor.rowcount
    logger.info(f"Removed {deleted_contributions} invalid contributions")

    # Fill null employment_status with 'unknown'
    cursor.execute("""
        UPDATE participants
        SET employment_status = 'unknown'
        WHERE employment_status IS NULL
    """)
    updated_participants = cursor.rowcount
    logger.info(f"Filled {updated_participants} null employment_status values")

    conn.commit()
    logger.info("Data cleaning complete")


def compute_features(conn):
    """
    Build participant-level features from clean data.

    Args:
        conn: SQLite database connection

    Returns:
        pd.DataFrame: Feature table with labels
    """
    logger.info("Computing features from months 1-18")

    # Base participant data
    participants_df = pd.read_sql_query("""
        SELECT
            p.participant_id,
            p.age,
            p.salary_band,
            pl.plan_type,
            a.balance,
            a.risk_profile
        FROM participants p
        JOIN plans pl ON p.plan_id = pl.plan_id
        JOIN accounts a ON p.participant_id = a.participant_id
    """, conn)

    logger.info(f"Loaded {len(participants_df)} participants")

    # Contribution features (months 1-18 only)
    train_months_str = "', '".join(TRAIN_MONTHS)
    contributions_df = pd.read_sql_query(f"""
        SELECT
            participant_id,
            COUNT(*) as contribution_count,
            AVG(amount) as avg_contribution,
            CASE
                WHEN COUNT(*) > 1 THEN
                    (SUM(amount * amount) - SUM(amount) * SUM(amount) / COUNT(*)) / (COUNT(*) - 1)
                ELSE 0
            END as contribution_variance,
            MAX(month) as last_contribution_month
        FROM contributions
        WHERE month IN ('{train_months_str}')
        GROUP BY participant_id
    """, conn)

    # Calculate std dev from variance
    contributions_df['contribution_std'] = np.sqrt(contributions_df['contribution_variance'].clip(lower=0))
    contributions_df = contributions_df.drop('contribution_variance', axis=1)

    # Months since last contribution
    contributions_df['months_since_last_contribution'] = contributions_df['last_contribution_month'].apply(
        lambda x: TRAIN_MONTHS.index(TRAIN_MONTHS[-1]) - TRAIN_MONTHS.index(x) if x in TRAIN_MONTHS else 18
    )

    # Early vs late contribution comparison
    early_months = TRAIN_MONTHS[:9]
    late_months = TRAIN_MONTHS[9:]

    early_months_str = "', '".join(early_months)
    late_months_str = "', '".join(late_months)

    early_contrib = pd.read_sql_query(f"""
        SELECT participant_id, AVG(amount) as early_avg
        FROM contributions
        WHERE month IN ('{early_months_str}')
        GROUP BY participant_id
    """, conn)

    late_contrib = pd.read_sql_query(f"""
        SELECT participant_id, AVG(amount) as late_avg
        FROM contributions
        WHERE month IN ('{late_months_str}')
        GROUP BY participant_id
    """, conn)

    contrib_change = early_contrib.merge(late_contrib, on='participant_id', how='outer')
    contrib_change['early_avg'] = contrib_change['early_avg'].fillna(0)
    contrib_change['late_avg'] = contrib_change['late_avg'].fillna(0)
    contrib_change['contribution_change_pct'] = np.where(
        contrib_change['early_avg'] > 0,
        ((contrib_change['late_avg'] - contrib_change['early_avg']) / contrib_change['early_avg']) * 100,
        0
    )

    # Transaction features (from all history)
    transactions_df = pd.read_sql_query("""
        SELECT
            participant_id,
            SUM(CASE WHEN txn_type = 'loan' THEN 1 ELSE 0 END) as loan_count,
            SUM(CASE WHEN txn_type = 'withdrawal' THEN 1 ELSE 0 END) as withdrawal_count
        FROM transactions
        GROUP BY participant_id
    """, conn)

    # Merge all features
    features = participants_df.merge(contributions_df, on='participant_id', how='left')
    features = features.merge(contrib_change[['participant_id', 'contribution_change_pct']],
                              on='participant_id', how='left')
    features = features.merge(transactions_df, on='participant_id', how='left')

    # Fill missing values
    features['avg_contribution'] = features['avg_contribution'].fillna(0)
    features['contribution_std'] = features['contribution_std'].fillna(0)
    features['months_since_last_contribution'] = features['months_since_last_contribution'].fillna(18)
    features['contribution_change_pct'] = features['contribution_change_pct'].fillna(-100)
    features['loan_count'] = features['loan_count'].fillna(0)
    features['withdrawal_count'] = features['withdrawal_count'].fillna(0)

    logger.info("Computing labels from months 19-24")

    # Compute label: stopped or reduced contributing in months 19-24
    label_months_str = "', '".join(LABEL_MONTHS)

    label_contrib = pd.read_sql_query(f"""
        SELECT
            participant_id,
            AVG(amount) as label_avg,
            COUNT(*) as label_count
        FROM contributions
        WHERE month IN ('{label_months_str}')
        GROUP BY participant_id
    """, conn)

    features = features.merge(label_contrib, on='participant_id', how='left')

    # Define label: stopped (no contributions) or reduced by >50%
    features['stopped_or_reduced_contributing'] = 0

    # Case 1: No contributions in label period
    features.loc[features['label_avg'].isnull(), 'stopped_or_reduced_contributing'] = 1

    # Case 2: Average contribution dropped by >50%
    features.loc[
        (features['label_avg'].notnull()) &
        (features['avg_contribution'] > 0) &
        (features['label_avg'] < features['avg_contribution'] * 0.5),
        'stopped_or_reduced_contributing'
    ] = 1

    # Drop intermediate columns
    features = features.drop(['last_contribution_month', 'label_avg', 'label_count',
                              'contribution_count'], axis=1)

    logger.info(f"Label distribution: {features['stopped_or_reduced_contributing'].value_counts().to_dict()}")

    return features


def main():
    """
    Run the complete ML pipeline.
    """
    logger.info("=" * 80)
    logger.info("Starting retirement analytics ML pipeline")
    logger.info("=" * 80)

    # Connect to database
    conn = sqlite3.connect(DB_PATH)

    # Validate
    validate_data(conn)

    # Clean
    clean_data(conn)

    # Build features
    features = compute_features(conn)

    # Save
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    features.to_csv(OUTPUT_PATH, index=False)
    logger.info(f"Saved {len(features)} feature records to {OUTPUT_PATH}")

    conn.close()
    logger.info("Pipeline complete")


if __name__ == '__main__':
    main()
