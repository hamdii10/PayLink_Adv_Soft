CREATE TABLE IF NOT EXISTS schema_migrations (version TEXT PRIMARY KEY, applied_at BIGINT NOT NULL);
CREATE TABLE IF NOT EXISTS users (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'customer',
 verification TEXT NOT NULL DEFAULT 'basic', blocked_until BIGINT NOT NULL DEFAULT 0,
 manual_block INTEGER NOT NULL DEFAULT 0, created_at BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS wallets (user_id TEXT PRIMARY KEY REFERENCES users(id), created_at BIGINT NOT NULL);
CREATE TABLE IF NOT EXISTS billers (id TEXT PRIMARY KEY, name TEXT NOT NULL, adapter TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS services (id TEXT PRIMARY KEY, biller_id TEXT NOT NULL REFERENCES billers(id), name TEXT NOT NULL, input_field TEXT NOT NULL, min_amount BIGINT, max_amount BIGINT, active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS fee_rules (biller_id TEXT PRIMARY KEY REFERENCES billers(id), rule TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS system_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS payments (
 reference TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), biller_id TEXT NOT NULL REFERENCES billers(id),
 agent_id TEXT REFERENCES users(id), account_number TEXT NOT NULL, amount BIGINT NOT NULL, fee BIGINT NOT NULL,
 idem_key TEXT NOT NULL, state TEXT NOT NULL, reason TEXT NOT NULL DEFAULT '',
 mock_mode TEXT NOT NULL DEFAULT 'success', created_at BIGINT NOT NULL, updated_at BIGINT NOT NULL,
 retry_count INTEGER NOT NULL DEFAULT 0, next_retry_at BIGINT, unknown_since BIGINT,
 UNIQUE(user_id, idem_key), CHECK(amount>0), CHECK(fee>=0)
);
CREATE TABLE IF NOT EXISTS ledger_entries (
 id TEXT PRIMARY KEY, wallet_id TEXT NOT NULL REFERENCES wallets(user_id), payment_ref TEXT REFERENCES payments(reference),
 available_delta BIGINT NOT NULL, held_delta BIGINT NOT NULL, reason TEXT NOT NULL, actor TEXT NOT NULL, created_at BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS payment_history (id TEXT PRIMARY KEY, payment_ref TEXT NOT NULL REFERENCES payments(reference), state TEXT NOT NULL, reason TEXT NOT NULL, created_at BIGINT NOT NULL);
CREATE TABLE IF NOT EXISTS audit_logs (id TEXT PRIMARY KEY, actor TEXT NOT NULL, action TEXT NOT NULL, entity TEXT NOT NULL, reason TEXT NOT NULL, created_at BIGINT NOT NULL);
CREATE TABLE IF NOT EXISTS commissions (payment_ref TEXT PRIMARY KEY REFERENCES payments(reference), agent_id TEXT NOT NULL REFERENCES users(id), amount BIGINT NOT NULL, created_at BIGINT NOT NULL);
CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, event_type TEXT NOT NULL, payload TEXT NOT NULL, created_at BIGINT NOT NULL, processed_at BIGINT);
CREATE TABLE IF NOT EXISTS notifications (
 id TEXT PRIMARY KEY, payment_ref TEXT NOT NULL REFERENCES payments(reference), channel TEXT NOT NULL,
 message TEXT NOT NULL, status TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, next_attempt BIGINT NOT NULL,
 UNIQUE(payment_ref, channel)
);
CREATE TABLE IF NOT EXISTS settlement_records (id TEXT PRIMARY KEY, biller_id TEXT NOT NULL REFERENCES billers(id), reference TEXT NOT NULL, amount BIGINT NOT NULL, status TEXT NOT NULL, created_at BIGINT NOT NULL);
CREATE TABLE IF NOT EXISTS reconciliation_reports (id TEXT PRIMARY KEY, biller_id TEXT NOT NULL, reference TEXT NOT NULL, local_state TEXT NOT NULL, remote_state TEXT NOT NULL, difference TEXT NOT NULL, created_at BIGINT NOT NULL);
CREATE INDEX IF NOT EXISTS payments_customer_time ON payments(user_id, created_at);
CREATE INDEX IF NOT EXISTS ledger_wallet ON ledger_entries(wallet_id);
CREATE INDEX IF NOT EXISTS event_pending ON events(processed_at, created_at);
CREATE INDEX IF NOT EXISTS payment_retry ON payments(state, next_retry_at);
