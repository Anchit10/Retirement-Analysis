"""Streamlit presentation layer for the retirement analytics dashboard."""
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.dashboard import (
    REPORTS,
    calculate_kpis,
    filter_participants,
    load_dashboard_data,
    monthly_contributions,
    prepare_participants,
    risk_distribution,
    top_high_risk,
)

COLORS = {"High": "#e05d5d", "Medium": "#e5a83b", "Low": "#29a37a"}

st.set_page_config(page_title="Retirement Analytics", page_icon="📊", layout="wide")
st.markdown("""
<style>
.stApp{background:#f4f7fb;color:#14243a;color-scheme:light}
[data-testid="stAppViewContainer"]{background:#f4f7fb;color:#14243a}
[data-testid="stHeader"]{background:transparent}
[data-testid="stSidebar"]{background:#14243a}
[data-testid="stSidebar"] *{color:#eef3fa}
[data-testid="stSidebar"] [data-baseweb="select"]>div{background:#fff;border-color:#dbe4ee}
[data-testid="stSidebar"] [data-baseweb="select"] *{color:#17263d}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p{color:#b9c7d9}
.block-container{padding-top:2rem;padding-bottom:3rem;max-width:1450px}
.eyebrow{color:#16846b;font-size:.75rem;font-weight:700;letter-spacing:.13em;text-transform:uppercase}
.page-title{font-size:2.1rem;font-weight:750;color:#14243a;margin:.2rem 0}
.page-subtitle{color:#64748b;margin:0 0 1.4rem}
.kpi-card{background:white;border:1px solid #e4eaf1;border-radius:12px;padding:18px 20px;min-height:112px;box-shadow:0 2px 8px #18304a0a}
.kpi-label{font-size:.76rem;color:#64748b;font-weight:600;white-space:nowrap}
.kpi-value{font-size:1.45rem;color:#14243a;font-weight:750;margin-top:8px;white-space:nowrap;letter-spacing:-.03em}
.section-title{font-size:1.08rem;font-weight:700;color:#14243a;margin:0}
.section-note{font-size:.82rem;color:#718096;margin:.25rem 0 .75rem}
div[data-testid="stVerticalBlockBorderWrapper"]{background:white;border-color:#e4eaf1;border-radius:12px}
@media(max-width:1100px){div[data-testid="stHorizontalBlock"]:has(.kpi-card){display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))}div[data-testid="stHorizontalBlock"]:has(.kpi-card)>div{width:auto!important;min-width:0!important;flex:none!important}div[data-testid="stHorizontalBlock"]:has(.section-title){display:grid!important;grid-template-columns:1fr}div[data-testid="stHorizontalBlock"]:has(.section-title)>div{width:auto!important;min-width:0!important;flex:none!important}}
</style>
""", unsafe_allow_html=True)

participants, features, trend_data = load_dashboard_data()
data = prepare_participants(participants, features)
st.sidebar.markdown("## Dashboard filters")
st.sidebar.caption("Refine the participant view")
age = st.sidebar.selectbox(
    "Age group", ["All"] + sorted(data["age_group"].dropna().unique())
)
plan = st.sidebar.selectbox(
    "Plan type", ["All"] + sorted(data["plan_type"].dropna().unique())
)
risk = st.sidebar.selectbox("Risk band", ["All", "High", "Medium", "Low"])
st.sidebar.divider()
st.sidebar.caption("Source: synthetic participant and plan data")

filtered = filter_participants(data, age, plan, risk)
kpis = calculate_kpis(filtered)
st.markdown(
    '<div class="eyebrow">Participant insights</div>'
    '<div class="page-title">Retirement analytics</div>'
    '<div class="page-subtitle">Contribution behavior and risk exposure '
    'across your plan portfolio</div>',
    unsafe_allow_html=True,
)
st.markdown(
    f"**{kpis['participants']:,} participants** in view · "
    f"{kpis['high_risk_count']:,} currently high risk"
)

cards = st.columns(4)
card_values = [
    ("Participants", f"{kpis['participants']:,}"),
    ("High risk", f"{kpis['high_risk_rate']:.1%}"),
    (
        "Avg. contribution",
        f"${kpis['average_contribution']:,.0f}"
        if kpis["average_contribution"] == kpis["average_contribution"]
        else "$0",
    ),
    ("High-risk exposure", f"${kpis['high_risk_exposure'] / 1_000_000:.2f}M"),
]
for column, (label, value) in zip(cards, card_values):
    column.markdown(
        f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div></div>',
        unsafe_allow_html=True,
    )

st.markdown("")
left, right = st.columns([1.55, 1])
with left:
    with st.container(border=True):
        st.markdown(
            '<div class="section-title">Monthly contributions</div>'
            '<div class="section-note">Total contribution volume by month '
            'and plan type</div>',
            unsafe_allow_html=True,
        )
        monthly = monthly_contributions(trend_data, plan)
        chart = px.line(
            monthly,
            x="month",
            y="total_contributions",
            color="plan_type",
            color_discrete_sequence=px.colors.qualitative.Safe,
        )
        chart.update_traces(
            line_width=2.5,
            hovertemplate="%{x|%b %Y}<br>$%{y:,.0f}<extra>%{fullData.name}</extra>",
        )
        chart.update_layout(
            template="plotly_white",
            height=330,
            margin=dict(l=8, r=8, t=10, b=8),
            paper_bgcolor="white",
            plot_bgcolor="white",
            font=dict(color="#526176"),
            legend_title_text="Plan type",
            legend=dict(font_color="#526176", title_font_color="#526176"),
            hovermode="x unified",
        )
        chart.update_yaxes(
            title=None,
            tickprefix="$",
            tickformat=",.2~s",
            tickfont_color="#526176",
            gridcolor="#edf1f5",
            zeroline=False,
        )
        chart.update_xaxes(title=None, showgrid=False, tickfont_color="#526176")
        st.plotly_chart(chart, width="stretch", config={"displayModeBar": False})

with right:
    with st.container(border=True):
        st.markdown(
            '<div class="section-title">Risk mix by plan</div>'
            '<div class="section-note">Participant count by current risk band</div>',
            unsafe_allow_html=True,
        )
        distribution = risk_distribution(filtered)
        if distribution.empty:
            st.info("No participants match the selected filters.")
        else:
            chart = px.bar(
                distribution,
                x="participants",
                y="plan_type",
                color="risk_band",
                orientation="h",
                color_discrete_map=COLORS,
                category_orders={"risk_band": ["Low", "Medium", "High"]},
            )
            chart.update_layout(
                template="plotly_white",
                barmode="stack",
                height=330,
                margin=dict(l=8, r=8, t=10, b=8),
                paper_bgcolor="white",
                plot_bgcolor="white",
                font=dict(color="#526176"),
                legend_title_text="Risk band",
                legend=dict(font_color="#526176", title_font_color="#526176"),
            )
            chart.update_xaxes(title=None, gridcolor="#edf1f5")
            chart.update_yaxes(title=None, categoryorder="total ascending")
            st.plotly_chart(chart, width="stretch", config={"displayModeBar": False})

st.markdown("")
with st.container(border=True):
    st.markdown(
        '<div class="section-title">Participants to review</div>'
        '<div class="section-note">Highest risk scores first · identifiers are masked</div>',
        unsafe_allow_html=True,
    )
    st.dataframe(
        top_high_risk(kpis["high_risk"]),
        hide_index=True,
        width="stretch",
    )

with st.expander("Model performance and feature importance"):
    metrics, image = st.columns([1, 1.3])
    metrics.dataframe(
        pd.read_csv(REPORTS / "metrics.csv"),
        hide_index=True,
        width="stretch",
    )
    image.image(REPORTS / "feature_importance.png", width="stretch")
