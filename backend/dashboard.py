"""Data loading and dashboard calculations for the Streamlit frontend."""
from pathlib import Path

import pandas as pd
import streamlit as st

BACKEND_DIR = Path(__file__).resolve().parent
REPORTS = BACKEND_DIR / "reports"
PROCESSED = BACKEND_DIR / "data" / "processed"


@st.cache_data
def load_dashboard_data():
    """Load exported participant, feature, and monthly trend data."""
    participants = pd.read_csv(REPORTS / "powerbi" / "participant_risk.csv")
    features = pd.read_csv(PROCESSED / "features.csv")
    trend = pd.read_csv(REPORTS / "powerbi" / "monthly_contribution_trend.csv")
    return participants, features, trend


def prepare_participants(participants, features):
    """Join required features and create safe display fields."""
    data = participants.merge(
        features[["participant_id", "avg_contribution"]],
        on="participant_id",
        how="left",
    )
    data["age_group"] = pd.cut(
        data["age"],
        [-float("inf"), 29, 39, 49, 59, float("inf")],
        labels=["Under 30", "30-39", "40-49", "50-59", "60+"],
    )
    data = data.sort_values("participant_id").copy()
    data["masked_id"] = [
        f"Member {number:04d}" for number in range(1, len(data) + 1)
    ]
    return data


def filter_participants(data, age, plan, risk):
    """Apply selected dashboard filters to participant records."""
    filtered = data
    if age != "All":
        filtered = filtered[filtered["age_group"] == age]
    if plan != "All":
        filtered = filtered[filtered["plan_type"] == plan]
    if risk != "All":
        filtered = filtered[filtered["risk_band"] == risk]
    return filtered


def calculate_kpis(filtered):
    """Calculate participant counts, risk rate, contribution, and exposure."""
    high_risk = filtered[filtered["risk_band"] == "High"]
    count = len(filtered)
    average = filtered["avg_contribution"].mean()
    return {
        "participants": count,
        "high_risk_count": len(high_risk),
        "high_risk_rate": len(high_risk) / count if count else 0,
        "average_contribution": average,
        "high_risk_exposure": high_risk["balance"].sum(),
        "high_risk": high_risk,
    }


def monthly_contributions(trend_data, plan):
    """Return monthly contribution totals for the selected plan."""
    trend = trend_data
    if plan != "All":
        trend = trend[trend["plan_type"] == plan]
    monthly = trend.groupby(
        ["month", "plan_type"], as_index=False
    )["total_contributions"].sum()
    monthly["month"] = pd.to_datetime(monthly["month"])
    return monthly


def risk_distribution(filtered):
    """Count participants in each plan and risk-band combination."""
    return (
        filtered.groupby(["plan_type", "risk_band"])
        .size()
        .reset_index(name="participants")
    )


def top_high_risk(high_risk):
    """Prepare a masked, formatted table of the 20 highest-risk participants."""
    table = high_risk.nlargest(20, "risk_score")[
        ["masked_id", "age_group", "plan_type", "risk_score", "balance"]
    ].copy()
    table["risk_score"] = table["risk_score"].map(lambda score: f"{score:.1%}")
    table["balance"] = table["balance"].map(lambda amount: f"${amount:,.0f}")
    return table.rename(
        columns={
            "masked_id": "Participant",
            "age_group": "Age group",
            "plan_type": "Plan type",
            "risk_score": "Risk score",
            "balance": "Balance",
        }
    )
