-- Retirement Analytics Database Schema

-- Plans table
CREATE TABLE plans (
    plan_id INTEGER PRIMARY KEY,
    plan_type TEXT NOT NULL,
    employer_sector TEXT NOT NULL
);

CREATE INDEX idx_plans_type ON plans(plan_type);
CREATE INDEX idx_plans_sector ON plans(employer_sector);

-- Participants table
CREATE TABLE participants (
    participant_id TEXT PRIMARY KEY,
    age INTEGER NOT NULL,
    join_date DATE NOT NULL,
    salary_band TEXT NOT NULL,
    plan_id INTEGER NOT NULL,
    employment_status TEXT,
    FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
);

CREATE INDEX idx_participants_plan ON participants(plan_id);
CREATE INDEX idx_participants_age ON participants(age);
CREATE INDEX idx_participants_status ON participants(employment_status);

-- Accounts table
CREATE TABLE accounts (
    account_id TEXT PRIMARY KEY,
    participant_id TEXT NOT NULL,
    balance REAL NOT NULL,
    risk_profile TEXT NOT NULL,
    FOREIGN KEY (participant_id) REFERENCES participants(participant_id)
);

CREATE INDEX idx_accounts_participant ON accounts(participant_id);
CREATE INDEX idx_accounts_risk ON accounts(risk_profile);

-- Contributions table
CREATE TABLE contributions (
    contribution_id INTEGER PRIMARY KEY,
    participant_id TEXT NOT NULL,
    month TEXT NOT NULL,
    amount REAL,
    FOREIGN KEY (participant_id) REFERENCES participants(participant_id)
);

CREATE INDEX idx_contributions_participant ON contributions(participant_id);
CREATE INDEX idx_contributions_month ON contributions(month);

-- Transactions table
CREATE TABLE transactions (
    txn_id INTEGER PRIMARY KEY,
    participant_id TEXT NOT NULL,
    txn_date DATE NOT NULL,
    txn_type TEXT NOT NULL,
    amount REAL NOT NULL,
    FOREIGN KEY (participant_id) REFERENCES participants(participant_id)
);

CREATE INDEX idx_transactions_participant ON transactions(participant_id);
CREATE INDEX idx_transactions_type ON transactions(txn_type);
CREATE INDEX idx_transactions_date ON transactions(txn_date);
