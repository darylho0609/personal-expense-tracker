-- FinTrack v0.2.0-alpha.1
-- Validation queries for migration 001_multi_account_management.
--
-- These queries are read-only. They can be run in psql, pgAdmin, or another
-- PostgreSQL client. The Python migration runner performs the equivalent
-- checks automatically inside the migration transaction.

-- ===========================================================================
-- PRE-MIGRATION BASELINE
-- Run before applying 001. Record the results in the migration report.
-- ===========================================================================

SELECT
    COUNT(*) AS transaction_count,
    COALESCE(SUM(Amount) FILTER (WHERE TransactionType = 'Income'), 0) AS total_income,
    COALESCE(SUM(Amount) FILTER (WHERE TransactionType = 'Expense'), 0) AS total_expense,
    COALESCE(SUM(
        CASE
            WHEN TransactionType = 'Income' THEN Amount
            WHEN TransactionType = 'Expense' THEN -Amount
            ELSE 0
        END
    ), 0) AS net_balance,
    COUNT(*) FILTER (WHERE TransactionType NOT IN ('Income', 'Expense')) AS unknown_type_count,
    COUNT(*) FILTER (WHERE Amount IS NULL) AS null_amount_count,
    COUNT(*) FILTER (WHERE Amount = 0) AS zero_amount_count,
    COUNT(*) FILTER (WHERE Amount < 0) AS negative_amount_count
FROM Transactions;

-- Expected pre-migration schema: six columns and no Accounts table.
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
  AND table_name IN ('accounts', 'schema_migrations')
ORDER BY table_name;

SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_schema = 'public'
  AND table_name = 'transactions'
ORDER BY ordinal_position;

-- ===========================================================================
-- POST-MIGRATION ROW-LEVEL SAFETY
-- ===========================================================================

-- Must return 0.
SELECT COUNT(*) AS null_account_count
FROM Transactions
WHERE AccountID IS NULL;

-- Must return 0.
SELECT COUNT(*) AS orphan_account_count
FROM Transactions AS t
LEFT JOIN Accounts AS a ON a.AccountID = t.AccountID
WHERE a.AccountID IS NULL;

-- Must return 0.
SELECT COUNT(*) AS invalid_account_type_count
FROM Accounts
WHERE AccountType NOT IN ('Cash', 'Bank', 'E-Wallet', 'Credit', 'Other');

-- Must return 0.
SELECT COUNT(*) AS blank_account_name_count
FROM Accounts
WHERE LENGTH(BTRIM(AccountName)) = 0;

-- ===========================================================================
-- POST-MIGRATION BALANCE VALIDATION
-- ===========================================================================

-- Per-account balances.
SELECT
    a.AccountID,
    a.AccountName,
    a.AccountType,
    a.IsActive,
    a.OpeningBalance,
    COUNT(t.TransactionID) AS transaction_count,
    COALESCE(SUM(CASE WHEN t.TransactionType = 'Income' THEN t.Amount ELSE 0 END), 0) AS total_income,
    COALESCE(SUM(CASE WHEN t.TransactionType = 'Expense' THEN t.Amount ELSE 0 END), 0) AS total_expense,
    a.OpeningBalance
        + COALESCE(SUM(
            CASE
                WHEN t.TransactionType = 'Income' THEN t.Amount
                WHEN t.TransactionType = 'Expense' THEN -t.Amount
                ELSE 0
            END
        ), 0) AS current_balance
FROM Accounts AS a
LEFT JOIN Transactions AS t ON t.AccountID = a.AccountID
GROUP BY
    a.AccountID,
    a.AccountName,
    a.AccountType,
    a.OpeningBalance,
    a.IsActive
ORDER BY
    a.IsActive DESC,
    LOWER(BTRIM(a.AccountName)),
    a.AccountID;

-- Reconciliation:
--   1. transaction_net must equal the pre-migration Net Balance.
--   2. account_total must equal opening balances plus all transaction net.
--   3. account_total must equal the sum of per-account current balances.
WITH transaction_totals AS (
    SELECT
        COALESCE(SUM(
            CASE
                WHEN TransactionType = 'Income' THEN Amount
                WHEN TransactionType = 'Expense' THEN -Amount
                ELSE 0
            END
        ), 0) AS transaction_net
    FROM Transactions
),
account_totals AS (
    SELECT
        COALESCE(SUM(OpeningBalance), 0) AS total_opening_balance
    FROM Accounts
),
account_balances AS (
    SELECT
        a.AccountID,
        a.OpeningBalance
            + COALESCE(SUM(
                CASE
                    WHEN t.TransactionType = 'Income' THEN t.Amount
                    WHEN t.TransactionType = 'Expense' THEN -t.Amount
                    ELSE 0
                END
            ), 0) AS current_balance
    FROM Accounts AS a
    LEFT JOIN Transactions AS t ON t.AccountID = a.AccountID
    GROUP BY a.AccountID, a.OpeningBalance
)
SELECT
    tt.transaction_net,
    at.total_opening_balance,
    tt.transaction_net + at.total_opening_balance AS expected_total_balance,
    (SELECT COALESCE(SUM(current_balance), 0) FROM account_balances) AS sum_of_account_balances,
    (SELECT COALESCE(SUM(current_balance), 0) FROM account_balances)
        = tt.transaction_net + at.total_opening_balance AS balances_reconcile
FROM transaction_totals AS tt
CROSS JOIN account_totals AS at;

-- ===========================================================================
-- CONSTRAINT / INDEX / MIGRATION REGISTRY CHECKS
-- ===========================================================================

SELECT conname, contype, confdeltype, confupdtype
FROM pg_constraint
WHERE LOWER(conname) IN (
    'fk_transactions_accounts',
    'ck_accounts_accounttype',
    'ck_accounts_openingbalancerange',
    'ck_accounts_accountnamenotblank'
)
ORDER BY conname;

SELECT indexname, indexdef
FROM pg_indexes
WHERE schemaname = 'public'
  AND LOWER(indexname) IN ('uq_accounts_activename', 'ix_transactions_accountid')
ORDER BY indexname;

SELECT version, applied_at
FROM schema_migrations
WHERE version = '001_multi_account_management';
