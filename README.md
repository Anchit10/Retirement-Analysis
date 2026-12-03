# Retirement Analytics: Contribution Attrition Prediction

Predict which retirement plan participants are likely to stop or reduce contributions, enabling proactive retention interventions. This system processes synthetic data through a complete ML pipeline and exports risk insights to Power BI dashboards.

## Architecture

```mermaid
graph LR
    A[Synthetic Data Generation] --> B[SQLite Database]
    B --> C[Validation & Cleaning]
    C --> D[Feature Engineering]
    D --> E[ML Models]
    E --> F[Power BI Export]

    style A fill:#e1f5ff
    style B fill:#fff4e1
    style C fill:#ffe1e1
    style D fill:#e1ffe1
    style E fill:#f0e1ff
    style F fill:#ffe1f5
```

## How to Run

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Generate synthetic data** (5,000 participants, 24 months)
   ```bash
   python backend/src/generate_data.py
   ```

3. **Load database**
   ```bash
   python backend/src/load_db.py
   ```

4. **Run ML pipeline** (validation, cleaning, feature engineering)
   ```bash
   python backend/src/pipeline.py
   ```

5. **Train models**
   ```bash
   python backend/src/train_model.py
   ```

6. **Export for Power BI**
   ```bash
   python backend/src/export_for_powerbi.py
   ```

7. **Run all tests**
   ```bash
   pytest backend/tests/
   ```

**OR** run the entire pipeline:
```bash
python backend/run_all.py
```

## Run the app

```bash
python backend/run_all.py
cd frontend
streamlit run app.py
```

## Key Results

| Model | Precision | Recall | F1 Score | ROC-AUC |
|-------|-----------|--------|----------|---------|
| Logistic Regression | 0.8098 | 0.9486 | 0.8737 | 0.9909 |
| **Random Forest** | **0.8820** | **0.8971** | **0.8895** | **0.9912** |

**Best Model**: Random Forest (selected based on F1 score)

**Top Predictive Features**:
1. Months since last contribution (37.9%)
2. Account balance (22.9%)
3. Contribution change % (10.6%)
4. Contribution volatility (10.4%)
5. Average contribution (7.9%)

**Label Distribution**: 17.5% at-risk (875/5000 participants)

## Data Note

⚠️ All data in this project is **synthetic** and generated using the Faker library with realistic attrition patterns. No real participant information is used.

## Limitations

1. **Synthetic patterns**: Model trained on artificially generated behavior may not capture real-world complexity
2. **Temporal coverage**: 24-month window may miss longer-term trends or seasonal patterns
3. **Feature scope**: Missing potentially valuable features like employer matching, vesting schedules, or external economic indicators

## Future Improvements

1. **Model enhancements**: Test gradient boosting (XGBoost, LightGBM), tune hyperparameters, add ensemble methods
2. **Feature engineering**: Add interaction terms, time-series features (rolling averages, trend slopes), external data (market conditions)
3. **Operational readiness**: Implement model monitoring, A/B testing framework, automated retraining pipeline, explainability tools (SHAP values)

## Power BI Dashboard

Dashboard specifications and export files are in `backend/reports/powerbi/`:
- `participant_risk.csv`: Individual participant risk scores
- `monthly_contribution_trend.csv`: Time-series aggregations
- `segment_summary.csv`: Risk analysis by demographics
- `dashboard_spec.md`: KPIs, visuals, slicers, and DAX measures

## Project Structure

```text
backend/
├── data/       # Raw and processed synthetic data
├── logs/       # Pipeline logs
├── reports/    # Models, metrics, and dashboard exports
├── sql/        # Database schema and queries
├── src/        # Data generation, processing, training, and export
├── tests/      # Backend tests
├── dashboard.py
└── run_all.py
frontend/
├── .streamlit/ # Streamlit theme configuration
└── app.py      # Dashboard UI
```

Shared project files such as `requirements.txt`, `README.md`, and `.gitignore`
remain at the repository root. See [CLAUDE.md](CLAUDE.md) for development
guidelines and token economy rules.
