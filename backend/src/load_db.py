"""
Load CSV data into SQLite database using schema.
"""
import logging
import sqlite3
from pathlib import Path

import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parents[1]
LOG_DIR = BACKEND_DIR / 'logs'
LOG_DIR.mkdir(exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / 'load_db.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Paths
DB_PATH = BACKEND_DIR / 'data' / 'processed' / 'retirement.db'
SCHEMA_PATH = BACKEND_DIR / 'sql' / 'schema.sql'
RAW_DATA_DIR = BACKEND_DIR / 'data' / 'raw'


def create_database():
    """Create SQLite database with schema."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Remove existing database
    if DB_PATH.exists():
        DB_PATH.unlink()
        logger.info(f"Removed existing database at {DB_PATH}")

    # Create new database and load schema
    conn = sqlite3.connect(DB_PATH)

    with open(SCHEMA_PATH, 'r') as f:
        schema_sql = f.read()

    conn.executescript(schema_sql)
    conn.commit()
    logger.info(f"Created database with schema from {SCHEMA_PATH}")

    return conn


def load_table(conn, table_name, csv_path):
    """Load CSV data into database table."""
    df = pd.read_csv(csv_path)

    # Remove duplicates if present
    if table_name == 'accounts':
        df = df.drop_duplicates(subset='account_id', keep='first')

    logger.info(f"Loading {len(df)} rows into {table_name}")

    df.to_sql(table_name, conn, if_exists='append', index=False)
    logger.info(f"Successfully loaded {table_name}")


def main():
    """Create database and load all CSV files."""
    logger.info("Starting database load process")

    # Create database
    conn = create_database()

    # Load tables in order (respecting foreign keys)
    tables = [
        ('plans', RAW_DATA_DIR / 'plans.csv'),
        ('participants', RAW_DATA_DIR / 'participants.csv'),
        ('accounts', RAW_DATA_DIR / 'accounts.csv'),
        ('contributions', RAW_DATA_DIR / 'contributions.csv'),
        ('transactions', RAW_DATA_DIR / 'transactions.csv')
    ]

    for table_name, csv_path in tables:
        load_table(conn, table_name, csv_path)

    # Verify row counts
    cursor = conn.cursor()
    print("\nDatabase row counts:")
    for table_name, _ in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        count = cursor.fetchone()[0]
        print(f"  {table_name}: {count}")

    conn.close()
    logger.info("Database load complete")


if __name__ == '__main__':
    main()
