-- =========================
-- CLEAN OLD TABLES
-- =========================
DROP TABLE IF EXISTS public.features CASCADE;
DROP TABLE IF EXISTS public.model_outputs CASCADE;
DROP TABLE IF EXISTS public.alerts CASCADE;
DROP TABLE IF EXISTS public.analyst_actions CASCADE;
DROP TABLE IF EXISTS public.fraud_patterns CASCADE;
DROP TABLE IF EXISTS public.transactions CASCADE;

-- =========================
-- TRANSACTIONS TABLE
-- =========================
CREATE TABLE public.transactions (
    txn_id UUID PRIMARY KEY,
    sender_vpa VARCHAR(100),
    receiver_vpa VARCHAR(100),
    amount FLOAT,
    device_id VARCHAR(100),
    city VARCHAR(50),
    timestamp TIMESTAMP,
    fraud_label INT DEFAULT 0,
    fraud_type VARCHAR(50)
);

-- =========================
-- FEATURES TABLE
-- =========================
CREATE TABLE public.features (
    txn_id UUID PRIMARY KEY REFERENCES public.transactions(txn_id) ON DELETE CASCADE,

    txn_count_1min INT,
    txn_count_5min INT,
    txn_count_1hr INT,
    amount_sum_1hr FLOAT,

    amount_zscore FLOAT,
    amount_vs_avg FLOAT,
    is_round INT,

    hour INT,
    day INT,
    is_weekend INT,
    is_night INT,

    is_new_device INT,
    device_count INT,

    vpa_age_days FLOAT,

    is_merchant INT,
    merchant_risk FLOAT,

    geo_risk FLOAT,
    is_geo_anomaly INT,

    pagerank_sender FLOAT,
    pagerank_receiver FLOAT,
    community_id INT,
    is_star INT,
    chain_length INT,
    fraud_proximity INT
);

-- =========================
-- MODEL OUTPUT TABLE
-- =========================
CREATE TABLE public.model_outputs (
    txn_id UUID PRIMARY KEY REFERENCES public.transactions(txn_id) ON DELETE CASCADE,

    fraud_prob FLOAT,
    iso_score FLOAT,
    recon_error FLOAT,

    ensemble_score FLOAT,
    risk_tier VARCHAR(20)
);

-- =========================
-- ALERTS TABLE
-- =========================
CREATE TABLE public.alerts (
    alert_id SERIAL PRIMARY KEY,
    txn_id UUID,
    risk_tier VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) DEFAULT 'OPEN'
);

-- =========================
-- ANALYST ACTIONS
-- =========================
CREATE TABLE public.analyst_actions (
    id SERIAL PRIMARY KEY,
    txn_id UUID,
    action VARCHAR(50),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- =========================
-- FRAUD PATTERN TABLE
-- =========================
CREATE TABLE public.fraud_patterns (
    pattern_name VARCHAR(50) PRIMARY KEY,
    description TEXT,
    action VARCHAR(50)
);

-- =========================
-- DEFAULT PATTERNS
-- =========================
INSERT INTO public.fraud_patterns (pattern_name, description, action) VALUES
('VELOCITY_SPIKE', 'High frequency transactions in short time', 'BLOCK'),
('LARGE_AMOUNT', 'Unusual large transaction', 'HOLD'),
('NEW_DEVICE', 'New device detected', 'HOLD'),
('MULE_CHAIN', 'Funds passing through multiple accounts', 'BLOCK'),
('VPA_IMPERSONATION', 'Fake VPA similar to merchant', 'ALERT')
ON CONFLICT (pattern_name) DO NOTHING;

-- =========================
-- INDEXES
-- =========================
CREATE INDEX idx_sender ON public.transactions(sender_vpa);
CREATE INDEX idx_receiver ON public.transactions(receiver_vpa);
CREATE INDEX idx_time ON public.transactions(timestamp);
CREATE INDEX idx_risk ON public.model_outputs(risk_tier);

-- =========================
-- VERIFY
-- =========================
SELECT column_name 
FROM information_schema.columns 
WHERE table_name = 'transactions';
