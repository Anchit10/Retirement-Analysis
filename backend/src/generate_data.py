"""
Generate synthetic retirement plan data with realistic contribution patterns.
"""
import logging
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import numpy as np
from faker import Faker

BACKEND_DIR = Path(__file__).resolve().parents[1]
LOG_DIR = BACKEND_DIR / 'logs'
LOG_DIR.mkdir(exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / 'generate_data.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Fixed seed for reproducibility
SEED = 42
np.random.seed(SEED)
Faker.seed(SEED)
fake = Faker()

# Configuration
N_PARTICIPANTS = 5000
N_MONTHS = 24
OUTPUT_DIR = BACKEND_DIR / 'data' / 'raw'


def generate_plans():
    """Generate retirement plan records."""
    plan_types = ['403b', '401k', 'IRA']
    sectors = ['education', 'healthcare', 'research', 'government']

    plans = pd.DataFrame({
        'plan_id': range(1, 21),
        'plan_type': np.random.choice(plan_types, 20),
        'employer_sector': np.random.choice(sectors, 20)
    })

    logger.info(f"Generated {len(plans)} plans")
    return plans


def generate_participants(plans):
    """Generate participant records with masked IDs."""
    participants = []

    for i in range(N_PARTICIPANTS):
        participant_id = f"P{i:06d}"
        age = np.random.randint(22, 68)

        # Join date in the past 2-15 years
        join_days_ago = np.random.randint(730, 5475)
        join_date = datetime.now() - timedelta(days=join_days_ago)

        # Salary bands correlate with age
        if age < 30:
            salary_band = np.random.choice(['20-40k', '40-60k'], p=[0.6, 0.4])
        elif age < 45:
            salary_band = np.random.choice(['40-60k', '60-80k', '80-100k'], p=[0.3, 0.4, 0.3])
        else:
            salary_band = np.random.choice(['60-80k', '80-100k', '100k+'], p=[0.3, 0.4, 0.3])

        employment_status = np.random.choice(['active', 'active', 'active', 'leave'], p=[0.85, 0.1, 0.03, 0.02])

        participants.append({
            'participant_id': participant_id,
            'age': age,
            'join_date': join_date.strftime('%Y-%m-%d'),
            'salary_band': salary_band,
            'plan_id': np.random.choice(plans['plan_id']),
            'employment_status': employment_status
        })

    df = pd.DataFrame(participants)

    # Inject nulls (1%)
    null_indices = np.random.choice(df.index, size=int(len(df) * 0.01), replace=False)
    df.loc[null_indices, 'employment_status'] = None

    logger.info(f"Generated {len(df)} participants")
    return df


def generate_accounts(participants):
    """Generate account records with balance and risk profile."""
    accounts = []

    for idx, row in participants.iterrows():
        # Balance correlates with age and time in plan
        join_year = int(row['join_date'][:4])
        years_in_plan = 2026 - join_year

        base_balance = years_in_plan * np.random.uniform(2000, 8000)
        balance = max(0, base_balance + np.random.normal(0, 5000))

        # Risk profile correlates with age
        if row['age'] < 35:
            risk_profile = np.random.choice(['moderate', 'aggressive'], p=[0.4, 0.6])
        elif row['age'] < 55:
            risk_profile = np.random.choice(['conservative', 'moderate', 'aggressive'], p=[0.3, 0.5, 0.2])
        else:
            risk_profile = np.random.choice(['conservative', 'moderate'], p=[0.7, 0.3])

        accounts.append({
            'account_id': f"A{idx:06d}",
            'participant_id': row['participant_id'],
            'balance': round(balance, 2),
            'risk_profile': risk_profile
        })

    df = pd.DataFrame(accounts)

    # Inject a few duplicates
    dup_indices = np.random.choice(df.index, size=5, replace=False)
    duplicates = df.loc[dup_indices].copy()
    df = pd.concat([df, duplicates], ignore_index=True)

    logger.info(f"Generated {len(df)} accounts (includes duplicates)")
    return df


def generate_contributions(participants, accounts):
    """Generate monthly contribution records with attrition patterns."""
    contributions = []
    contribution_id = 0

    # Identify at-risk participants (15-20% will reduce/stop contributing)
    at_risk_count = int(N_PARTICIPANTS * 0.175)

    # At-risk factors: low salary, older age, low balance
    accounts_df = accounts.drop_duplicates('participant_id')
    merged = participants.merge(accounts_df, on='participant_id')

    # Score risk
    merged['risk_score'] = 0
    merged.loc[merged['salary_band'].isin(['20-40k', '40-60k']), 'risk_score'] += 2
    merged.loc[merged['age'] > 60, 'risk_score'] += 2
    merged.loc[merged['balance'] < 10000, 'risk_score'] += 3

    at_risk_ids = merged.nlargest(at_risk_count, 'risk_score')['participant_id'].tolist()

    # Generate contributions for 24 months
    start_date = datetime.now() - timedelta(days=730)

    for i in range(N_MONTHS):
        month_date = start_date + timedelta(days=30 * i)
        is_recent = i >= 18  # Last 6 months

        for pid in participants['participant_id']:
            # Determine contribution amount
            salary = participants.loc[participants['participant_id'] == pid, 'salary_band'].values[0]

            if '20-40k' in salary:
                base_amount = np.random.uniform(50, 200)
            elif '40-60k' in salary:
                base_amount = np.random.uniform(150, 400)
            elif '60-80k' in salary:
                base_amount = np.random.uniform(300, 600)
            elif '80-100k' in salary:
                base_amount = np.random.uniform(500, 900)
            else:
                base_amount = np.random.uniform(700, 1500)

            # At-risk participants reduce/stop in recent months
            if pid in at_risk_ids and is_recent:
                # 60% stop completely, 40% reduce to 20-30%
                if np.random.random() < 0.6:
                    continue  # Skip contribution
                else:
                    base_amount *= np.random.uniform(0.2, 0.3)

            amount = round(base_amount, 2)

            contributions.append({
                'contribution_id': contribution_id,
                'participant_id': pid,
                'month': month_date.strftime('%Y-%m'),
                'amount': amount
            })
            contribution_id += 1

    df = pd.DataFrame(contributions)

    # Inject nulls and negative amounts
    null_indices = np.random.choice(df.index, size=int(len(df) * 0.01), replace=False)
    df.loc[null_indices, 'amount'] = None

    neg_indices = np.random.choice(df.index, size=10, replace=False)
    df.loc[neg_indices, 'amount'] = -abs(df.loc[neg_indices, 'amount'])

    logger.info(f"Generated {len(df)} contributions")
    return df


def generate_transactions(participants):
    """Generate transaction records (withdrawals, loans, transfers)."""
    transactions = []
    txn_id = 0

    # About 30% of participants have transactions
    active_pids = np.random.choice(
        participants['participant_id'],
        size=int(N_PARTICIPANTS * 0.3),
        replace=False
    )

    start_date = datetime.now() - timedelta(days=730)

    for pid in active_pids:
        # 1-5 transactions per active participant
        n_txns = np.random.randint(1, 6)

        for _ in range(n_txns):
            txn_date = start_date + timedelta(days=np.random.randint(0, 730))
            txn_type = np.random.choice(['withdrawal', 'loan', 'transfer'], p=[0.4, 0.3, 0.3])

            if txn_type == 'transfer':
                amount = round(np.random.uniform(100, 5000), 2)
            elif txn_type == 'loan':
                amount = round(np.random.uniform(1000, 20000), 2)
            else:  # withdrawal
                amount = round(np.random.uniform(500, 10000), 2)

            transactions.append({
                'txn_id': txn_id,
                'participant_id': pid,
                'txn_date': txn_date.strftime('%Y-%m-%d'),
                'txn_type': txn_type,
                'amount': amount
            })
            txn_id += 1

    df = pd.DataFrame(transactions)
    logger.info(f"Generated {len(df)} transactions")
    return df


def main():
    """Generate all synthetic data and save to CSV."""
    logger.info("Starting synthetic data generation")

    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Generate tables
    plans = generate_plans()
    participants = generate_participants(plans)
    accounts = generate_accounts(participants)
    contributions = generate_contributions(participants, accounts)
    transactions = generate_transactions(participants)

    # Save to CSV
    plans.to_csv(OUTPUT_DIR / 'plans.csv', index=False)
    participants.to_csv(OUTPUT_DIR / 'participants.csv', index=False)
    accounts.to_csv(OUTPUT_DIR / 'accounts.csv', index=False)
    contributions.to_csv(OUTPUT_DIR / 'contributions.csv', index=False)
    transactions.to_csv(OUTPUT_DIR / 'transactions.csv', index=False)

    logger.info("Data generation complete")

    # Print row counts
    print(f"\nRow counts:")
    print(f"  plans: {len(plans)}")
    print(f"  participants: {len(participants)}")
    print(f"  accounts: {len(accounts)}")
    print(f"  contributions: {len(contributions)}")
    print(f"  transactions: {len(transactions)}")


if __name__ == '__main__':
    main()
