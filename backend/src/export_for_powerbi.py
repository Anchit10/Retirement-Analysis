"""
Export predictions and aggregated data for Power BI reporting.
"""
import logging
import sqlite3
from pathlib import Path

import pandas as pd
import numpy as np

BACKEND_DIR = Path(__file__).resolve().parents[1]
LOG_DIR = BACKEND_DIR / 'logs'
LOG_DIR.mkdir(exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / 'export_powerbi.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Paths
DB_PATH = BACKEND_DIR / 'data' / 'processed' / 'retirement.db'
PREDICTIONS_PATH = BACKEND_DIR / 'reports' / 'predictions.csv'
OUTPUT_DIR = BACKEND_DIR / 'reports' / 'powerbi'


def export_participant_risk():
    """
    Export participant-level risk data with demographic and account details.
    """
    logger.info("Exporting participant risk data")

    # Load predictions
    predictions = pd.read_csv(PREDICTIONS_PATH)

    # Load participant, plan, and account data
    conn = sqlite3.connect(DB_PATH)

    participant_data = pd.read_sql_query("""
        SELECT
            p.participant_id,
            p.age,
            CASE
                WHEN p.age < 30 THEN 'Under 30'
                WHEN p.age < 40 THEN '30-39'
                WHEN p.age < 50 THEN '40-49'
                WHEN p.age < 60 THEN '50-59'
                ELSE '60+'
            END AS age_group,
            p.salary_band,
            p.employment_status,
            p.join_date,
            pl.plan_type,
            pl.employer_sector,
            a.balance,
            a.risk_profile
        FROM participants p
        JOIN plans pl ON p.plan_id = pl.plan_id
        JOIN accounts a ON p.participant_id = a.participant_id
    """, conn)

    # Merge with predictions
    risk_data = participant_data.merge(predictions, on='participant_id', how='inner')

    # Save
    output_path = OUTPUT_DIR / 'participant_risk.csv'
    risk_data.to_csv(output_path, index=False)
    logger.info(f"Saved {len(risk_data)} records to {output_path}")

    conn.close()
    return risk_data


def export_monthly_contribution_trend():
    """
    Export monthly contribution trends for time-series analysis.
    """
    logger.info("Exporting monthly contribution trend")

    conn = sqlite3.connect(DB_PATH)

    trend_data = pd.read_sql_query("""
        SELECT
            c.month,
            pl.plan_type,
            pl.employer_sector,
            COUNT(DISTINCT c.participant_id) AS active_contributors,
            SUM(c.amount) AS total_contributions,
            AVG(c.amount) AS avg_contribution,
            MIN(c.amount) AS min_contribution,
            MAX(c.amount) AS max_contribution
        FROM contributions c
        JOIN participants p ON c.participant_id = p.participant_id
        JOIN plans pl ON p.plan_id = pl.plan_id
        WHERE c.amount > 0
        GROUP BY c.month, pl.plan_type, pl.employer_sector
        ORDER BY c.month, pl.plan_type
    """, conn)

    # Save
    output_path = OUTPUT_DIR / 'monthly_contribution_trend.csv'
    trend_data.to_csv(output_path, index=False)
    logger.info(f"Saved {len(trend_data)} records to {output_path}")

    conn.close()
    return trend_data


def export_segment_summary(risk_data):
    """
    Export aggregated summaries by age group, plan type, and risk band.

    Args:
        risk_data: Participant risk DataFrame
    """
    logger.info("Exporting segment summary")

    # Aggregate by multiple dimensions
    segments = []

    # By age group and risk band
    age_risk = risk_data.groupby(['age_group', 'risk_band']).agg({
        'participant_id': 'count',
        'balance': ['sum', 'mean'],
        'risk_score': 'mean'
    }).reset_index()
    age_risk.columns = ['age_group', 'risk_band', 'participant_count',
                        'total_balance', 'avg_balance', 'avg_risk_score']
    age_risk['segment_type'] = 'Age Group'
    age_risk['segment_name'] = age_risk['age_group']

    # By plan type and risk band
    plan_risk = risk_data.groupby(['plan_type', 'risk_band']).agg({
        'participant_id': 'count',
        'balance': ['sum', 'mean'],
        'risk_score': 'mean'
    }).reset_index()
    plan_risk.columns = ['plan_type', 'risk_band', 'participant_count',
                         'total_balance', 'avg_balance', 'avg_risk_score']
    plan_risk['segment_type'] = 'Plan Type'
    plan_risk['segment_name'] = plan_risk['plan_type']

    # By employer sector and risk band
    sector_risk = risk_data.groupby(['employer_sector', 'risk_band']).agg({
        'participant_id': 'count',
        'balance': ['sum', 'mean'],
        'risk_score': 'mean'
    }).reset_index()
    sector_risk.columns = ['employer_sector', 'risk_band', 'participant_count',
                           'total_balance', 'avg_balance', 'avg_risk_score']
    sector_risk['segment_type'] = 'Employer Sector'
    sector_risk['segment_name'] = sector_risk['employer_sector']

    # Combine all segments
    summary = pd.concat([
        age_risk[['segment_type', 'segment_name', 'risk_band', 'participant_count',
                  'total_balance', 'avg_balance', 'avg_risk_score']],
        plan_risk[['segment_type', 'segment_name', 'risk_band', 'participant_count',
                   'total_balance', 'avg_balance', 'avg_risk_score']],
        sector_risk[['segment_type', 'segment_name', 'risk_band', 'participant_count',
                     'total_balance', 'avg_balance', 'avg_risk_score']]
    ], ignore_index=True)

    # Save
    output_path = OUTPUT_DIR / 'segment_summary.csv'
    summary.to_csv(output_path, index=False)
    logger.info(f"Saved {len(summary)} records to {output_path}")

    return summary


def main():
    """
    Export all Power BI datasets.
    """
    logger.info("=" * 80)
    logger.info("Starting Power BI export")
    logger.info("=" * 80)

    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Export datasets
    risk_data = export_participant_risk()
    export_monthly_contribution_trend()
    export_segment_summary(risk_data)

    logger.info("Power BI export complete")
    print(f"\nExported 3 files to {OUTPUT_DIR}/")


if __name__ == '__main__':
    main()
