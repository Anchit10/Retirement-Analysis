# Power BI Dashboard Specification

## KPI Cards (5)
1. **% At-Risk Participants**: `DIVIDE(COUNTROWS(FILTER(participant_risk, [risk_band] IN {"Medium","High"})), COUNTROWS(participant_risk))`
2. **Total Plan Assets**: `SUM(participant_risk[balance])`
3. **High-Risk Balance Exposure**: `SUMX(FILTER(participant_risk, [risk_band]="High"), [balance])`
4. **Average Monthly Contribution**: `AVERAGE(monthly_contribution_trend[avg_contribution])`
5. **Active Contributors (Latest Month)**: `CALCULATE(SUM(monthly_contribution_trend[active_contributors]), FILTER(monthly_contribution_trend, [month] = MAX(monthly_contribution_trend[month])))`

## Visuals (4)

### 1. Risk Distribution by Age Group (Stacked Bar Chart)
- **Axis**: age_group (from participant_risk)
- **Legend**: risk_band
- **Values**: COUNT of participant_id

### 2. Monthly Contribution Trend (Line Chart)
- **Axis**: month (from monthly_contribution_trend)
- **Legend**: plan_type
- **Values**: total_contributions

### 3. Risk Score vs Balance (Scatter Plot)
- **X-Axis**: balance (from participant_risk)
- **Y-Axis**: risk_score
- **Legend**: risk_band
- **Size**: balance

### 4. Segment Performance Heatmap (Matrix)
- **Rows**: segment_name (from segment_summary)
- **Columns**: risk_band
- **Values**: participant_count (color by avg_risk_score)

## Slicers (3)
1. **Plan Type** (from participant_risk[plan_type])
2. **Employer Sector** (from participant_risk[employer_sector])
3. **Date Range** (from monthly_contribution_trend[month])

## DAX Measures (3)

```dax
// 1. At-Risk Rate
At-Risk Rate = 
DIVIDE(
    COUNTROWS(FILTER(participant_risk, participant_risk[risk_band] IN {"Medium", "High"})),
    COUNTROWS(participant_risk),
    0
) * 100

// 2. Contribution Decline MoM %
Contribution Decline % = 
VAR CurrentMonth = MAX(monthly_contribution_trend[month])
VAR PrevMonth = CALCULATE(MAX(monthly_contribution_trend[month]), monthly_contribution_trend[month] < CurrentMonth)
VAR CurrentTotal = CALCULATE(SUM(monthly_contribution_trend[total_contributions]), monthly_contribution_trend[month] = CurrentMonth)
VAR PrevTotal = CALCULATE(SUM(monthly_contribution_trend[total_contributions]), monthly_contribution_trend[month] = PrevMonth)
RETURN DIVIDE(CurrentTotal - PrevTotal, PrevTotal, 0) * 100

// 3. High-Risk Exposure %
High-Risk Exposure % = 
DIVIDE(
    SUMX(FILTER(participant_risk, participant_risk[risk_band] = "High"), participant_risk[balance]),
    SUM(participant_risk[balance]),
    0
) * 100
```
