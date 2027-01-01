-- FinTrack v0.2.0-alpha.1
-- Rollback: 001_multi_account_management
-- Database: PostgreSQL
--
-- This rollback removes the account relationship and Accounts table added by
-- migration 001. It does NOT delete rows from Transactions.
--
-- Warning: after the migration has been used to assign accounts, rolling back
-- discards AccountID assignments and Opening Balances. The Phase 1 full
-- database backup remains the recovery path if those assignments matter.
--
-- The database.migrate runner wraps this file in one transaction.

ALTER TABLE Transactions
    DROP CONSTRAINT IF EXISTS FK_Transactions_Accounts;

DROP INDEX IF EXISTS IX_Transactions_AccountID;

ALTER TABLE Transactions
    DROP COLUMN IF EXISTS AccountID;

DROP TABLE IF EXISTS Accounts;

DO $$
BEGIN
    IF to_regclass('public.schema_migrations') IS NOT NULL THEN
        DELETE FROM schema_migrations
        WHERE version = '001_multi_account_management';
    END IF;
END $$;
