-- Business Intelligence Queries for Retirement Analytics

-- 1. Average contribution amount by age group
SELECT
    CASE
        WHEN p.age < 30 THEN 'Under 30'
        WHEN p.age < 40 THEN '30-39'
        WHEN p.age < 50 THEN '40-49'
        WHEN p.age < 60 THEN '50-59'
        ELSE '60+'
    END AS age_group,
    COUNT(DISTINCT c.participant_id) AS participant_count,
    ROUND(AVG(c.amount), 2) AS avg_contribution
FROM participants p
JOIN contributions c ON p.participant_id = c.participant_id
WHERE c.amount IS NOT NULL AND c.amount > 0
GROUP BY age_group
ORDER BY age_group;

-- 2. Monthly contribution trend over time
SELECT
    month,
    COUNT(DISTINCT participant_id) AS active_contributors,
    ROUND(SUM(amount), 2) AS total_contributions,
    ROUND(AVG(amount), 2) AS avg_contribution
FROM contributions
WHERE amount IS NOT NULL AND amount > 0
GROUP BY month
ORDER BY month;

-- 3. Participants with no contributions in the last 3 months
SELECT
    p.participant_id,
    p.age,
    p.salary_band,
    p.employment_status,
    a.balance
FROM participants p
LEFT JOIN accounts a ON p.participant_id = a.participant_id
WHERE p.participant_id NOT IN (
    SELECT DISTINCT participant_id
    FROM contributions
    WHERE month >= '2026-09' AND amount IS NOT NULL AND amount > 0
)
ORDER BY a.balance DESC
LIMIT 20;

-- 4. Withdrawal and loan transaction counts by plan type
SELECT
    pl.plan_type,
    pl.employer_sector,
    COUNT(CASE WHEN t.txn_type = 'withdrawal' THEN 1 END) AS withdrawal_count,
    COUNT(CASE WHEN t.txn_type = 'loan' THEN 1 END) AS loan_count,
    ROUND(AVG(CASE WHEN t.txn_type = 'withdrawal' THEN t.amount END), 2) AS avg_withdrawal,
    ROUND(AVG(CASE WHEN t.txn_type = 'loan' THEN t.amount END), 2) AS avg_loan
FROM transactions t
JOIN participants p ON t.participant_id = p.participant_id
JOIN plans pl ON p.plan_id = pl.plan_id
WHERE t.txn_type IN ('withdrawal', 'loan')
GROUP BY pl.plan_type, pl.employer_sector
ORDER BY withdrawal_count DESC;

-- 5. Top 10 account balances by risk profile
SELECT
    a.risk_profile,
    a.participant_id,
    a.balance,
    p.age,
    p.salary_band
FROM accounts a
JOIN participants p ON a.participant_id = p.participant_id
WHERE a.risk_profile IN ('conservative', 'moderate', 'aggressive')
ORDER BY a.balance DESC
LIMIT 10;

-- 6. Participants with high transaction activity and declining contributions (subquery example)
SELECT
    p.participant_id,
    p.age,
    p.salary_band,
    txn_data.txn_count,
    txn_data.total_txn_amount,
    contrib_recent.recent_avg,
    contrib_old.old_avg,
    ROUND((contrib_recent.recent_avg - contrib_old.old_avg), 2) AS contribution_change
FROM participants p
JOIN (
    SELECT participant_id, COUNT(*) AS txn_count, SUM(amount) AS total_txn_amount
    FROM transactions
    GROUP BY participant_id
    HAVING txn_count >= 3
) txn_data ON p.participant_id = txn_data.participant_id
LEFT JOIN (
    SELECT participant_id, AVG(amount) AS recent_avg
    FROM contributions
    WHERE month >= '2026-09' AND amount > 0
    GROUP BY participant_id
) contrib_recent ON p.participant_id = contrib_recent.participant_id
LEFT JOIN (
    SELECT participant_id, AVG(amount) AS old_avg
    FROM contributions
    WHERE month < '2026-06' AND amount > 0
    GROUP BY participant_id
) contrib_old ON p.participant_id = contrib_old.participant_id
WHERE contrib_recent.recent_avg < contrib_old.old_avg * 0.5
ORDER BY contribution_change
LIMIT 15;

-- 7. Cross-table analysis: contribution behavior by plan sector and risk profile (3+ table JOIN)
SELECT
    pl.employer_sector,
    a.risk_profile,
    COUNT(DISTINCT p.participant_id) AS participant_count,
    ROUND(AVG(a.balance), 2) AS avg_balance,
    ROUND(AVG(c.amount), 2) AS avg_contribution,
    COUNT(t.txn_id) AS transaction_count
FROM plans pl
JOIN participants p ON pl.plan_id = p.plan_id
JOIN accounts a ON p.participant_id = a.participant_id
LEFT JOIN contributions c ON p.participant_id = c.participant_id AND c.amount > 0
LEFT JOIN transactions t ON p.participant_id = t.participant_id
GROUP BY pl.employer_sector, a.risk_profile
ORDER BY pl.employer_sector, a.risk_profile;

-- 8. At-risk participants: low balance, recent withdrawals, declining contributions (4-table JOIN)
SELECT
    p.participant_id,
    p.age,
    p.salary_band,
    pl.plan_type,
    a.balance,
    a.risk_profile,
    recent_contrib.contrib_count AS recent_contributions,
    recent_txn.withdrawal_count
FROM participants p
JOIN plans pl ON p.plan_id = pl.plan_id
JOIN accounts a ON p.participant_id = a.participant_id
LEFT JOIN (
    SELECT participant_id, COUNT(*) AS contrib_count
    FROM contributions
    WHERE month >= '2026-09' AND amount > 0
    GROUP BY participant_id
) recent_contrib ON p.participant_id = recent_contrib.participant_id
LEFT JOIN (
    SELECT participant_id, COUNT(*) AS withdrawal_count
    FROM transactions
    WHERE txn_type IN ('withdrawal', 'loan') AND txn_date >= '2026-09-01'
    GROUP BY participant_id
) recent_txn ON p.participant_id = recent_txn.participant_id
WHERE a.balance < 15000
    AND (recent_contrib.contrib_count IS NULL OR recent_contrib.contrib_count < 2)
ORDER BY a.balance ASC, recent_txn.withdrawal_count DESC
LIMIT 25;
