"""
Run the complete retirement analytics pipeline end-to-end.
"""
import logging
import os
import subprocess
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
LOG_DIR = BACKEND_DIR / 'logs'
LOG_DIR.mkdir(exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / 'run_all.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def run_script(script_path, description):
    """
    Run a Python script and handle errors.

    Args:
        script_path: Path to the script
        description: Human-readable description of the step

    Returns:
        bool: True if successful, False otherwise
    """
    logger.info("=" * 80)
    logger.info(f"Step: {description}")
    logger.info("=" * 80)

    try:
        result = subprocess.run(
            [sys.executable, script_path],
            capture_output=True,
            text=True,
            check=True,
            cwd=BACKEND_DIR,
        )
        logger.info(f"✓ {description} completed successfully")
        print(result.stdout)
        return True

    except subprocess.CalledProcessError as e:
        logger.error(f"✗ {description} failed with exit code {e.returncode}")
        logger.error(f"Error output:\n{e.stderr}")
        print(f"\nError in {description}:", file=sys.stderr)
        print(e.stderr, file=sys.stderr)
        return False


def main():
    """
    Execute the complete pipeline.
    """
    logger.info("Starting retirement analytics pipeline")
    os.chdir(BACKEND_DIR)
    logger.info(f"Working directory: {Path.cwd()}")

    # Pipeline steps
    steps = [
        ('src/generate_data.py', 'Generate synthetic data'),
        ('src/load_db.py', 'Load data into SQLite database'),
        ('src/pipeline.py', 'Run validation, cleaning, and feature engineering'),
        ('src/train_model.py', 'Train and evaluate ML models'),
        ('src/export_for_powerbi.py', 'Export data for Power BI')
    ]

    # Execute each step
    for script_path, description in steps:
        success = run_script(script_path, description)

        if not success:
            logger.error(f"Pipeline stopped at: {description}")
            logger.error("Fix the error and rerun, or run remaining steps manually")
            sys.exit(1)

    logger.info("=" * 80)
    logger.info("Pipeline complete! All steps executed successfully")
    logger.info("=" * 80)
    logger.info("\nOutputs:")
    logger.info("  - Database: data/processed/retirement.db")
    logger.info("  - Features: data/processed/features.csv")
    logger.info("  - Model: reports/model.joblib")
    logger.info("  - Metrics: reports/metrics.csv")
    logger.info("  - Predictions: reports/predictions.csv")
    logger.info("  - Power BI files: reports/powerbi/")
    logger.info("\nNext step: Import Power BI files and build dashboard")


if __name__ == '__main__':
    main()
