-- Mines Research v2.1.2 – Supabase / PostgreSQL schema (pay-per-round model)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE IF NOT EXISTS users (
    id              SERIAL PRIMARY KEY,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    email           VARCHAR(255) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    display_name    VARCHAR(120),
    is_admin        BOOLEAN NOT NULL DEFAULT FALSE,
    is_primary_owner BOOLEAN NOT NULL DEFAULT FALSE,
    is_suspended    BOOLEAN NOT NULL DEFAULT FALSE,
    free_predictions_used INTEGER NOT NULL DEFAULT 0,
    free_predictions_used_at TIMESTAMPTZ,
    registration_ip VARCHAR(64),
    last_login_at   TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS ix_users_email ON users(email);

CREATE TABLE IF NOT EXISTS payments (
    id              SERIAL PRIMARY KEY,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    user_id         INTEGER NOT NULL REFERENCES users(id),
    reference       VARCHAR(64) NOT NULL,
    amount_kobo     INTEGER NOT NULL,
    currency        VARCHAR(8) NOT NULL DEFAULT 'NGN',
    method          VARCHAR(32) NOT NULL DEFAULT 'paystack',
    purpose         VARCHAR(32) NOT NULL DEFAULT 'prediction_round',
    status          VARCHAR(32) NOT NULL DEFAULT 'pending',
    paystack_status VARCHAR(32),
    channel         VARCHAR(32),
    verified_at     TIMESTAMPTZ,
    webhook_processed BOOLEAN NOT NULL DEFAULT FALSE,
    bank_reference  VARCHAR(128),
    evidence_url    TEXT,
    admin_note      TEXT,
    confirmed_by    INTEGER,
    consumed_at     TIMESTAMPTZ,
    prediction_id   INTEGER,
    round_id        VARCHAR(64)
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_payment_reference ON payments(reference);
CREATE INDEX IF NOT EXISTS ix_payments_user_status ON payments(user_id, status);

CREATE TABLE IF NOT EXISTS predictions (
    id              SERIAL PRIMARY KEY,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at      TIMESTAMPTZ,
    user_id         INTEGER REFERENCES users(id),
    round_id        VARCHAR(64) NOT NULL UNIQUE,
    previous_mines  JSONB NOT NULL,
    client_seed     TEXT NOT NULL,
    server_seed     TEXT,
    server_seed_hash TEXT,
    seed_status     VARCHAR(32) NOT NULL DEFAULT 'unknown',
    nonce           VARCHAR(64),
    predicted_positions JSONB NOT NULL,
    combination_score DOUBLE PRECISION,
    algorithm_version VARCHAR(64) NOT NULL,
    operations      INTEGER,
    duration_seconds DOUBLE PRECISION,
    reliability     VARCHAR(32),
    result_json     JSONB,
    payment_id      INTEGER,
    amount_paid_kobo INTEGER NOT NULL DEFAULT 0,
    is_free         BOOLEAN NOT NULL DEFAULT FALSE,
    status          VARCHAR(32) NOT NULL DEFAULT 'active',
    review_status   VARCHAR(32) NOT NULL DEFAULT 'pending',
    actual_mines    JSONB,
    outcome_all_safe BOOLEAN,
    outcome_safe_count INTEGER,
    outcome_hit_count INTEGER
);
CREATE INDEX IF NOT EXISTS ix_predictions_user_created ON predictions(user_id, created_at);
CREATE INDEX IF NOT EXISTS ix_predictions_expires ON predictions(expires_at);

CREATE TABLE IF NOT EXISTS round_reviews (
    id              SERIAL PRIMARY KEY,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ,
    prediction_id   INTEGER NOT NULL UNIQUE REFERENCES predictions(id) ON DELETE CASCADE,
    round_id        VARCHAR(64) NOT NULL,
    user_id         INTEGER NOT NULL REFERENCES users(id),
    safe_count_reported INTEGER NOT NULL,
    outcome_label   VARCHAR(32) NOT NULL,
    actual_mine_positions JSONB,
    stake_amount_naira DOUBLE PRECISION,
    financial_outcome VARCHAR(32),
    financial_profit_naira DOUBLE PRECISION,
    screenshot_url  TEXT,
    comments        TEXT,
    admin_verified  BOOLEAN NOT NULL DEFAULT FALSE,
    admin_flagged   BOOLEAN NOT NULL DEFAULT FALSE,
    admin_notes     TEXT,
    verified_by     INTEGER,
    verified_at     TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS rounds (
    id              SERIAL PRIMARY KEY,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    user_id         INTEGER REFERENCES users(id),
    server_seed     TEXT NOT NULL,
    client_seed     TEXT NOT NULL,
    nonce           VARCHAR(64),
    combined_string TEXT,
    combination_method VARCHAR(64) NOT NULL DEFAULT 'direct',
    sha512_hash     TEXT,
    decimal_value   TEXT,
    supplied_hash   TEXT,
    hash_verification VARCHAR(32) NOT NULL DEFAULT 'NOT_CHECKED',
    mine_count      INTEGER NOT NULL,
    notes           TEXT,
    actual_mine_positions JSONB,
    candidate_results JSONB,
    best_match_algorithm VARCHAR(128),
    any_exact_match BOOLEAN NOT NULL DEFAULT FALSE,
    research_notes  TEXT
);

CREATE TABLE IF NOT EXISTS app_settings (
    id              SERIAL PRIMARY KEY,
    key             VARCHAR(64) NOT NULL,
    value_json      JSONB NOT NULL DEFAULT '{}',
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by      INTEGER
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_app_settings_key ON app_settings(key);

CREATE TABLE IF NOT EXISTS payment_methods (
    id              SERIAL PRIMARY KEY,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    code            VARCHAR(32) NOT NULL UNIQUE,
    name            VARCHAR(64) NOT NULL,
    enabled         BOOLEAN NOT NULL DEFAULT TRUE,
    instructions    TEXT,
    config_json     JSONB,
    sort_order      INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS algorithm_versions (
    id              SERIAL PRIMARY KEY,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    version         VARCHAR(64) NOT NULL UNIQUE,
    description     TEXT,
    is_active       BOOLEAN NOT NULL DEFAULT FALSE,
    is_disabled     BOOLEAN NOT NULL DEFAULT FALSE,
    math_notes      TEXT,
    total_reviews   INTEGER NOT NULL DEFAULT 0,
    count_4_of_4    INTEGER NOT NULL DEFAULT 0,
    count_3_of_4    INTEGER NOT NULL DEFAULT 0,
    count_2_of_4    INTEGER NOT NULL DEFAULT 0,
    count_1_of_4    INTEGER NOT NULL DEFAULT 0,
    count_0_of_4    INTEGER NOT NULL DEFAULT 0,
    count_abandoned INTEGER NOT NULL DEFAULT 0,
    count_unknown   INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS admin_audit_logs (
    id              SERIAL PRIMARY KEY,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    admin_id        INTEGER NOT NULL,
    action          VARCHAR(64) NOT NULL,
    target_type     VARCHAR(32),
    target_id       VARCHAR(64),
    details_json    JSONB,
    ip_address      VARCHAR(64)
);

INSERT INTO payment_methods (code, name, enabled, sort_order, instructions)
VALUES
  ('paystack', 'Paystack (Card / Transfer / USSD)', TRUE, 1, NULL),
  ('bank_transfer', 'Direct Bank Transfer', TRUE, 2, 'Configure bank details in Admin Settings.')
ON CONFLICT (code) DO NOTHING;

INSERT INTO algorithm_versions (version, description, is_active, math_notes)
VALUES (
  'exhaustive-v1',
  'Exhaustive ranking of 12,650 combinations for 3-mine / 4-candidate configuration.',
  TRUE,
  'Experimental. Not a verified winning system.'
)
ON CONFLICT (version) DO NOTHING;

INSERT INTO app_settings (key, value_json) VALUES
  ('price_per_round_kobo', '{"value": 10000}'),
  ('price_per_round_naira', '{"value": 100}'),
  ('free_predictions_per_account', '{"value": 1}'),
  ('history_retention_hours', '{"value": 48}'),
  ('payments_enabled', '{"value": false}'),
  ('prediction_enabled', '{"value": true}'),
  ('maintenance_mode', '{"value": false}'),
  ('announcement', '{"value": ""}'),
  ('active_algorithm_version', '{"value": "exhaustive-v1"}')
ON CONFLICT (key) DO NOTHING;

ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE predictions ENABLE ROW LEVEL SECURITY;
ALTER TABLE round_reviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE app_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE admin_audit_logs ENABLE ROW LEVEL SECURITY;

CREATE OR REPLACE FUNCTION cleanup_expired_predictions()
RETURNS TABLE(deleted_predictions BIGINT, deleted_reviews BIGINT)
LANGUAGE plpgsql SECURITY DEFINER
SET search_path = public, pg_temp AS $$
DECLARE
  pred_ids INTEGER[];
  del_preds BIGINT;
  del_revs BIGINT;
BEGIN
  SELECT ARRAY_AGG(id) INTO pred_ids FROM predictions
  WHERE expires_at IS NOT NULL AND expires_at < NOW();
  IF pred_ids IS NULL THEN
    RETURN QUERY SELECT 0::BIGINT, 0::BIGINT;
    RETURN;
  END IF;
  DELETE FROM round_reviews WHERE prediction_id = ANY(pred_ids);
  GET DIAGNOSTICS del_revs = ROW_COUNT;
  DELETE FROM predictions WHERE id = ANY(pred_ids);
  GET DIAGNOSTICS del_preds = ROW_COUNT;
  RETURN QUERY SELECT del_preds, del_revs;
END;
$$;
