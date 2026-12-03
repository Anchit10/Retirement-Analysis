# retirement-analytics

## Goal
Predict retirement plan participants likely to stop contributing using a SQL → Python → ML → Power BI pipeline.

## Stack
- **Data**: SQLite (sqlite3), Faker for synthetic generation
- **Processing**: Python, pandas, numpy
- **ML**: scikit-learn, joblib
- **Visualization**: matplotlib, Power BI
- **Testing**: pytest

## Development Rules
1. **Data privacy**: Synthetic data only, no PII, mask all participant IDs
2. **Code style**: 
   - Use logging instead of print statements
   - Keep functions small (<50 lines) with clear docstrings
   - Write beginner-readable code with comments
   - Follow PEP 8 naming conventions
3. **Testing**: Write tests for data processing and model functions
4. **Logging**: Log to `logs/` directory with timestamps

## Project Structure
- `data/raw/`: Raw synthetic data exports
- `data/processed/`: Cleaned, feature-engineered data
- `sql/`: SQL scripts for data extraction
- `src/`: Core Python modules
- `notebooks/`: Exploratory analysis
- `reports/`: Output reports and visualizations
- `tests/`: Unit and integration tests
- `logs/`: Application logs

## Token Economy (Claude Instructions)
- Do not re-read files unless changes were made
- Do not explain code unless explicitly asked
- Keep replies under 5 lines after completing tasks
- Confirm task completion with file counts only
