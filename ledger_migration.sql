CREATE TABLE IF NOT EXISTS accounts (
    id UUID PRIMARY KEY,
    name TEXT NOT NULL,
    type TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS wallets (
    id UUID PRIMARY KEY,
    account_id UUID,
    balance NUMERIC DEFAULT 0
);

CREATE TABLE IF NOT EXISTS ledger_entries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    debit_account UUID,
    credit_account UUID,
    amount NUMERIC NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);
