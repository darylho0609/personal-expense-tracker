"""Idempotent migration runner for FinTrack database changes.

Phase 2A adds migration 001 for multi-account management. The runner is not
executed against the production database until the separate Phase 2B gate is
approved.

Examples:
    python -m database.migrate status
    python -m database.migrate preflight
    python -m database.migrate up --confirm
    python -m database.migrate validate
    python -m database.migrate down --confirm
"""

import argparse
import json
from decimal import Decimal
from pathlib import Path

from database.connection import create_connection

MIGRATION_VERSION = "001_multi_account_management"
MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"
UP_SQL_PATH = MIGRATIONS_DIR / f"{MIGRATION_VERSION}.up.sql"
DOWN_SQL_PATH = MIGRATIONS_DIR / f"{MIGRATION_VERSION}.down.sql"

MIGRATION_LOCK_NAMESPACE = "fintrack"
MIGRATION_LOCK_RESOURCE = "schema_migrations"
LOCK_TIMEOUT = "10s"
STATEMENT_TIMEOUT = "120s"

CORE_BASELINE_FIELDS = (
    "transaction_count",
    "total_income",
    "total_expense",
    "net_balance",
)


class MigrationError(Exception):
    """Raised when a migration or its validation fails."""


class MigrationConfirmationRequired(MigrationError):
    """Raised when a destructive migration action lacks confirmation."""


def _read_sql(path):
    if not path.exists():
        raise MigrationError(f"Migration SQL file not found: {path}")

    return path.read_text(encoding="utf-8")


def _baseline(cursor):
    cursor.execute(
        """
        SELECT
            COUNT(*) AS transaction_count,
            COALESCE(
                SUM(Amount) FILTER (WHERE TransactionType = 'Income'),
                0
            ) AS total_income,
            COALESCE(
                SUM(Amount) FILTER (WHERE TransactionType = 'Expense'),
                0
            ) AS total_expense,
            COALESCE(SUM(
                CASE
                    WHEN TransactionType = 'Income' THEN Amount
                    WHEN TransactionType = 'Expense' THEN -Amount
                    ELSE 0
                END
            ), 0) AS net_balance,
            COUNT(*) FILTER (
                WHERE TransactionType NOT IN ('Income', 'Expense')
            ) AS unknown_type_count,
            COUNT(*) FILTER (WHERE Amount IS NULL) AS null_amount_count,
            COUNT(*) FILTER (WHERE Amount = 0) AS zero_amount_count,
            COUNT(*) FILTER (WHERE Amount < 0) AS negative_amount_count,
            MIN(TransactionDate) AS min_transaction_date,
            MAX(TransactionDate) AS max_transaction_date
        FROM Transactions;
        """
    )

    row = cursor.fetchone()

    return {
        "transaction_count": row[0],
        "total_income": row[1],
        "total_expense": row[2],
        "net_balance": row[3],
        "unknown_type_count": row[4],
        "null_amount_count": row[5],
        "zero_amount_count": row[6],
        "negative_amount_count": row[7],
        "min_transaction_date": row[8],
        "max_transaction_date": row[9],
    }


def _compare_core_baseline(before, after):
    mismatches = []

    for field in CORE_BASELINE_FIELDS:
        before_value = before[field]
        after_value = after[field]

        if isinstance(before_value, Decimal) or isinstance(after_value, Decimal):
            equal = Decimal(before_value) == Decimal(after_value)
        else:
            equal = before_value == after_value

        if not equal:
            mismatches.append(
                f"{field}: before={before_value}, after={after_value}"
            )

    if mismatches:
        raise MigrationError(
            "Transaction baseline changed during migration: "
            + "; ".join(mismatches)
        )


def _account_total(cursor):
    cursor.execute(
        """
        SELECT
            COALESCE(SUM(a.OpeningBalance), 0)
            + COALESCE((
                SELECT SUM(
                    CASE
                        WHEN TransactionType = 'Income' THEN Amount
                        WHEN TransactionType = 'Expense' THEN -Amount
                        ELSE 0
                    END
                )
                FROM Transactions
            ), 0)
        FROM Accounts AS a;
        """
    )

    return cursor.fetchone()[0]


def _schema_check(cursor):
    cursor.execute("SELECT to_regclass('public.schema_migrations');")
    migrations_table = cursor.fetchone()[0]

    cursor.execute("SELECT to_regclass('public.Accounts');")
    accounts_table = cursor.fetchone()[0]

    cursor.execute(
        """
        SELECT is_nullable
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'transactions'
          AND column_name = 'accountid';
        """
    )
    account_column = cursor.fetchone()

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM pg_constraint
        WHERE LOWER(conname) = LOWER('FK_Transactions_Accounts');
        """
    )
    foreign_key_count = cursor.fetchone()[0]

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM pg_indexes
        WHERE schemaname = 'public'
          AND LOWER(indexname) = LOWER('IX_Transactions_AccountID');
        """
    )
    index_count = cursor.fetchone()[0]

    migration_applied = False

    if migrations_table is not None:
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM schema_migrations
            WHERE version = %s;
            """,
            (MIGRATION_VERSION,),
        )
        migration_applied = cursor.fetchone()[0] > 0

    return {
        "schema_migrations_table": migrations_table is not None,
        "accounts_table": accounts_table is not None,
        "account_id_column_exists": account_column is not None,
        "account_id_nullable": (
            account_column[0] if account_column is not None else None
        ),
        "foreign_key_exists": foreign_key_count > 0,
        "account_id_index_exists": index_count > 0,
        "migration_version_applied": migration_applied,
    }


def _json_safe(value):
    if isinstance(value, Decimal):
        return format(value, "f")

    if hasattr(value, "isoformat"):
        return value.isoformat()

    return value


def _begin_safe_transaction(cursor):
    """Apply transaction-local timeouts and a cross-process advisory lock."""
    cursor.execute(
        "SELECT set_config('lock_timeout', %s, true);",
        (LOCK_TIMEOUT,),
    )
    cursor.execute(
        "SELECT set_config('statement_timeout', %s, true);",
        (STATEMENT_TIMEOUT,),
    )
    cursor.execute(
        "SELECT pg_advisory_xact_lock(hashtext(%s), hashtext(%s));",
        (MIGRATION_LOCK_NAMESPACE, MIGRATION_LOCK_RESOURCE),
    )


def _applied_schema_issues(schema):
    issues = []

    if not schema["accounts_table"]:
        issues.append("Accounts table is missing")

    if not schema["account_id_column_exists"]:
        issues.append("Transactions.AccountID is missing")

    if schema["account_id_nullable"] != "NO":
        issues.append("Transactions.AccountID is not NOT NULL")

    if not schema["foreign_key_exists"]:
        issues.append("Transactions -> Accounts foreign key is missing")

    if not schema["account_id_index_exists"]:
        issues.append("Transactions.AccountID index is missing")

    return issues


def preflight():
    connection = create_connection()

    if connection is None:
        raise MigrationError("Unable to connect to database for preflight.")

    try:
        cursor = connection.cursor()
        baseline = _baseline(cursor)
        schema = _schema_check(cursor)
        cursor.close()

        return {
            "baseline": {
                key: _json_safe(value)
                for key, value in baseline.items()
            },
            "schema": schema,
            "warnings": [
                f"{baseline['zero_amount_count']} zero-amount transaction(s) "
                "exist and will be preserved."
            ] if baseline["zero_amount_count"] else [],
        }

    finally:
        connection.close()


def status():
    connection = create_connection()

    if connection is None:
        raise MigrationError("Unable to connect to database for status.")

    try:
        cursor = connection.cursor()
        schema = _schema_check(cursor)
        cursor.close()
        return schema

    finally:
        connection.close()


def up(confirm=False):
    if not confirm:
        raise MigrationConfirmationRequired(
            "Apply migration with up(confirm=True) or CLI: "
            "python -m database.migrate up --confirm"
        )

    sql = _read_sql(UP_SQL_PATH)
    connection = create_connection()

    if connection is None:
        raise MigrationError("Unable to connect to database for migration.")

    connection.autocommit = False
    cursor = None

    try:
        cursor = connection.cursor()
        _begin_safe_transaction(cursor)

        cursor.execute("SELECT to_regclass('public.schema_migrations');")
        migrations_table = cursor.fetchone()[0]

        if migrations_table is not None:
            cursor.execute(
                "SELECT COUNT(*) FROM schema_migrations WHERE version = %s;",
                (MIGRATION_VERSION,),
            )

            if cursor.fetchone()[0] > 0:
                schema = _schema_check(cursor)
                issues = _applied_schema_issues(schema)

                if issues:
                    raise MigrationError(
                        "Migration registry says version "
                        f"'{MIGRATION_VERSION}' is applied, but the actual "
                        "database structure is inconsistent: "
                        + "; ".join(issues)
                    )

                connection.rollback()
                return {
                    "status": "already_applied",
                    "version": MIGRATION_VERSION,
                    "schema": schema,
                }

        before = _baseline(cursor)

        # The migration file contains multiple PostgreSQL statements.
        # psycopg sends the complete string to the server in one transaction.
        cursor.execute(sql)

        after = _baseline(cursor)
        _compare_core_baseline(before, after)

        schema = _schema_check(cursor)

        if not schema["accounts_table"]:
            raise MigrationError("Accounts table was not created.")

        if not schema["account_id_column_exists"]:
            raise MigrationError("Transactions.AccountID was not created.")

        if schema["account_id_nullable"] != "NO":
            raise MigrationError("Transactions.AccountID is still nullable.")

        if not schema["foreign_key_exists"]:
            raise MigrationError("Account foreign key was not created.")

        if not schema["account_id_index_exists"]:
            raise MigrationError("AccountID index was not created.")

        if not schema["migration_version_applied"]:
            raise MigrationError("Migration version was not recorded.")

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM Transactions
            WHERE AccountID IS NULL;
            """
        )
        null_count = cursor.fetchone()[0]

        if null_count != 0:
            raise MigrationError(
                f"{null_count} transaction(s) still have NULL AccountID."
            )

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM Transactions AS t
            LEFT JOIN Accounts AS a ON a.AccountID = t.AccountID
            WHERE a.AccountID IS NULL;
            """
        )
        orphan_count = cursor.fetchone()[0]

        if orphan_count != 0:
            raise MigrationError(
                f"{orphan_count} transaction(s) have invalid AccountID."
            )

        account_total = _account_total(cursor)

        if Decimal(account_total) != Decimal(after["net_balance"]):
            raise MigrationError(
                "Account total does not reconcile with transaction net: "
                f"account_total={account_total}, "
                f"net={after['net_balance']}"
            )

        connection.commit()

        return {
            "status": "applied",
            "version": MIGRATION_VERSION,
            "baseline_before": {
                key: _json_safe(value) for key, value in before.items()
            },
            "baseline_after": {
                key: _json_safe(value) for key, value in after.items()
            },
            "account_total": _json_safe(account_total),
            "schema": schema,
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def down(confirm=False):
    if not confirm:
        raise MigrationConfirmationRequired(
            "Roll back with down(confirm=True) or CLI: "
            "python -m database.migrate down --confirm"
        )

    sql = _read_sql(DOWN_SQL_PATH)
    connection = create_connection()

    if connection is None:
        raise MigrationError("Unable to connect to database for rollback.")

    connection.autocommit = False
    cursor = None

    try:
        cursor = connection.cursor()
        _begin_safe_transaction(cursor)
        cursor.execute(sql)
        connection.commit()

        return {
            "status": "rolled_back",
            "version": MIGRATION_VERSION,
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def validate_migration():
    connection = create_connection()

    if connection is None:
        raise MigrationError("Unable to connect to database for validation.")

    try:
        cursor = connection.cursor()
        baseline = _baseline(cursor)
        schema = _schema_check(cursor)

        null_account_count = None
        orphan_account_count = None
        account_total = None
        balance_rows = []

        if schema["account_id_column_exists"]:
            cursor.execute(
                """
                SELECT COUNT(*)
                FROM Transactions
                WHERE AccountID IS NULL;
                """
            )
            null_account_count = cursor.fetchone()[0]

            cursor.execute(
                """
                SELECT COUNT(*)
                FROM Transactions AS t
                LEFT JOIN Accounts AS a ON a.AccountID = t.AccountID
                WHERE a.AccountID IS NULL;
                """
            )
            orphan_account_count = cursor.fetchone()[0]

        if schema["accounts_table"]:
            account_total = _account_total(cursor)

            cursor.execute(
                """
                SELECT
                    a.AccountID,
                    a.AccountName,
                    a.OpeningBalance,
                    COUNT(t.TransactionID),
                    COALESCE(SUM(
                        CASE
                            WHEN t.TransactionType = 'Income' THEN t.Amount
                            WHEN t.TransactionType = 'Expense' THEN -t.Amount
                            ELSE 0
                        END
                    ), 0)
                FROM Accounts AS a
                LEFT JOIN Transactions AS t ON t.AccountID = a.AccountID
                GROUP BY a.AccountID, a.AccountName, a.OpeningBalance
                ORDER BY a.AccountID;
                """
            )
            balance_rows = cursor.fetchall()

        cursor.close()

        reconciles = (
            account_total is not None
            and Decimal(account_total) == Decimal(baseline["net_balance"])
        )

        return {
            "baseline": {
                key: _json_safe(value)
                for key, value in baseline.items()
            },
            "schema": schema,
            "null_account_count": null_account_count,
            "orphan_account_count": orphan_account_count,
            "account_total": _json_safe(account_total),
            "balances_reconcile": reconciles,
            "accounts": [
                {
                    "account_id": row[0],
                    "account_name": row[1],
                    "opening_balance": _json_safe(row[2]),
                    "transaction_count": row[3],
                    "transaction_net": _json_safe(row[4]),
                }
                for row in balance_rows
            ],
        }

    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(
        description="FinTrack database migration runner."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("status")
    subparsers.add_parser("preflight")
    subparsers.add_parser("validate")

    up_parser = subparsers.add_parser("up")
    up_parser.add_argument("--confirm", action="store_true")

    down_parser = subparsers.add_parser("down")
    down_parser.add_argument("--confirm", action="store_true")

    args = parser.parse_args()

    if args.command == "status":
        result = status()
    elif args.command == "preflight":
        result = preflight()
    elif args.command == "validate":
        result = validate_migration()
    elif args.command == "up":
        result = up(confirm=args.confirm)
    elif args.command == "down":
        result = down(confirm=args.confirm)
    else:
        parser.error("Unknown command.")
        return

    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
