"""Phase 3A regression test on a restored Phase 1 backup.

The test creates a disposable database, restores the Phase 1 dump, applies the
multi-account migration, exercises transaction CRUD through the new account
fields, checks analytics, archives/restores/merges accounts, rolls back, and
drops the disposable database. It never migrates the formal Neon database.

Run from the project root:

    python -m database.test_phase3_regression
"""

import os
import shutil
import socket
import subprocess
import sys
import tomllib
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import parse_qs, urlparse, urlunparse

import psycopg

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def load_configured_url():
    environment_url = os.environ.get("DATABASE_URL")

    if environment_url:
        return environment_url

    secrets_path = PROJECT_ROOT / ".streamlit" / "secrets.toml"

    with secrets_path.open("rb") as secrets_file:
        return tomllib.load(secrets_file)["DATABASE_URL"]


def direct_url(url):
    parsed = urlparse(url)
    host = parsed.hostname or ""

    if "-pooler" in host:
        host = host.replace("-pooler", "")

    netloc = parsed.netloc.replace(parsed.hostname or "", host)
    return urlunparse(parsed._replace(netloc=netloc))


def find_phase1_dump():
    backup_root = PROJECT_ROOT.parent / "FinTrack_Backups"
    dumps = sorted(
        backup_root.glob("fintrack_*/fintrack_neondb_*.dump"),
        key = lambda path: path.stat().st_mtime,
        reverse = True,
    )

    if not dumps:
        raise RuntimeError(f"No Phase 1 dump found under {backup_root}")

    return dumps[0]


def find_pg_restore():
    configured = shutil.which("pg_restore")

    if configured:
        return configured

    default = Path(r"C:\Program Files\PostgreSQL\18\bin\pg_restore.exe")

    if default.exists():
        return str(default)

    raise RuntimeError("pg_restore executable was not found.")


def transaction_baseline(connection):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                COUNT(*),
                COALESCE(SUM(Amount) FILTER (WHERE TransactionType = 'Income'), 0),
                COALESCE(SUM(Amount) FILTER (WHERE TransactionType = 'Expense'), 0),
                COALESCE(SUM(
                    CASE
                        WHEN TransactionType = 'Income' THEN Amount
                        WHEN TransactionType = 'Expense' THEN -Amount
                        ELSE 0
                    END
                ), 0)
            FROM Transactions;
            """
        )
        count, income, expense, net = cursor.fetchone()

    return {
        "count": count,
        "income": income,
        "expense": expense,
        "net": net,
    }


def main():
    dump_path = find_phase1_dump()
    pg_restore = find_pg_restore()
    configured_url = direct_url(load_configured_url())
    parsed = urlparse(configured_url)
    host = parsed.hostname
    port = parsed.port or 5432
    username = parsed.username
    password = parsed.password
    query = parse_qs(parsed.query or "")
    sslmode = query.get("sslmode", ["require"])[0]
    channel_binding = query.get("channel_binding", [None])[0]

    test_db_name = (
        "fintrack_test_phase3_"
        + datetime.now().strftime("%Y%m%d_%H%M%S")
    )
    test_url = urlunparse(parsed._replace(path=f"/{test_db_name}"))

    ipv4 = next(
        (
            address[4][0]
            for address in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
            if address[0] == socket.AF_INET
        ),
        None,
    )

    restore_env = os.environ.copy()
    restore_env["PGPASSWORD"] = password or ""
    restore_env["PGSSLMODE"] = sslmode

    if ipv4:
        restore_env["PGHOSTADDR"] = ipv4

    if channel_binding:
        restore_env["PGCHANNELBINDING"] = channel_binding

    admin_connection = psycopg.connect(configured_url, autocommit=True)

    try:
        with admin_connection.cursor() as cursor:
            cursor.execute(f'CREATE DATABASE "{test_db_name}";')

        restore = subprocess.run(
            [
                pg_restore,
                f"--host={host}",
                f"--port={port}",
                f"--username={username}",
                f"--dbname={test_db_name}",
                "--no-owner",
                "--no-acl",
                str(dump_path),
            ],
            env = restore_env,
            capture_output = True,
            text = True,
            timeout = 300,
        )

        if restore.returncode != 0:
            raise RuntimeError(
                "pg_restore failed: " + restore.stderr.strip()
            )

        os.environ["DATABASE_URL"] = test_url

        from core.analytics import load_transactions_df, monthly_totals
        from database import accounts
        from database.migrate import down as migration_down
        from database.migrate import up as migration_up
        from database.transactions import (
            delete_transaction_by_id,
            get_transaction_by_id,
            get_transactions,
            insert_transaction,
            update_transaction,
        )

        pre_connection = psycopg.connect(test_url)

        try:
            before = transaction_baseline(pre_connection)
            with pre_connection.cursor() as cursor:
                cursor.execute(
                    "SELECT TransactionID FROM Transactions ORDER BY TransactionID;"
                )
                original_transaction_ids = [row[0] for row in cursor.fetchall()]
        finally:
            pre_connection.close()

        applied = migration_up(confirm=True)
        assert applied["status"] == "applied"

        balances = accounts.get_account_balances(include_inactive=True)
        assert balances is not None
        assert len(balances) == 1
        assert balances[0]["account_name"] == "Unassigned"
        assert balances[0]["transaction_count"] == before["count"]
        assert balances[0]["current_balance"] == before["net"]

        cash = accounts.create_account("Cash", 250, "Cash")
        cimb = accounts.create_account("CIMB", 1250, "Bank")
        tng = accounts.create_account("Touch 'n Go", 120, "E-Wallet")

        total_before_tx = accounts.get_total_balance()

        assert insert_transaction(
            "Expense",
            "Food",
            15.00,
            datetime.now().date(),
            "Regression expense",
            cimb["account_id"],
        )
        assert insert_transaction(
            "Income",
            "Allowance",
            100.00,
            datetime.now().date(),
            "Regression income",
            cash["account_id"],
        )

        transactions = get_transactions()
        assert transactions is not None
        assert all(len(row) == 8 for row in transactions)
        assert len(transactions) == before["count"] + 2

        expense_row = next(
            row for row in transactions
            if row[5] == "Regression expense"
        )
        assert expense_row[6] == cimb["account_id"]
        assert expense_row[7] == "CIMB"

        transaction_id = expense_row[0]
        fetched = get_transaction_by_id(transaction_id)
        assert fetched is not None
        assert len(fetched) == 8
        assert fetched[7] == "CIMB"

        cimb_balance = next(
            row for row in accounts.get_account_balances(include_inactive=True)
            if row["account_id"] == cimb["account_id"]
        )
        assert cimb_balance["current_balance"] == 1235

        total_before_account_edit = accounts.get_total_balance()

        # Change only the account: Total Balance must remain unchanged.
        assert update_transaction(
            transaction_id,
            "Expense",
            "Food",
            15.00,
            datetime.now().date(),
            "Regression expense",
            cash["account_id"],
        )

        cimb_after_account_edit = next(
            row for row in accounts.get_account_balances(include_inactive=True)
            if row["account_id"] == cimb["account_id"]
        )
        cash_after_account_edit = next(
            row for row in accounts.get_account_balances(include_inactive=True)
            if row["account_id"] == cash["account_id"]
        )
        assert cimb_after_account_edit["current_balance"] == 1250
        assert cash_after_account_edit["current_balance"] == 335
        assert accounts.get_total_balance() == total_before_account_edit

        total_before_amount_edit = accounts.get_total_balance()

        # Increase the expense from 15 to 20: Total decreases by exactly 5.
        assert update_transaction(
            transaction_id,
            "Expense",
            "Food",
            20.00,
            datetime.now().date(),
            "Regression expense",
            cash["account_id"],
        )

        cash_after_edit = next(
            row for row in accounts.get_account_balances(include_inactive=True)
            if row["account_id"] == cash["account_id"]
        )
        assert cash_after_edit["current_balance"] == 330
        assert (
            accounts.get_total_balance()
            == total_before_amount_edit - Decimal("5.00")
        )

        assert delete_transaction_by_id(transaction_id)
        cash_after_delete = next(
            row for row in accounts.get_account_balances(include_inactive=True)
            if row["account_id"] == cash["account_id"]
        )
        assert cash_after_delete["current_balance"] == 350

        # Analytics must accept the extended eight-column transaction shape.
        transactions_df = load_transactions_df()
        assert transactions_df is not None
        assert len(transactions_df.columns) == 8
        assert "Account" in transactions_df.columns
        assert "Account ID" in transactions_df.columns
        assert not monthly_totals(transactions_df).empty

        # Archived accounts remain in Total Balance.
        total_before_archive = accounts.get_total_balance()
        accounts.archive_account(cash["account_id"])
        assert accounts.get_total_balance() == total_before_archive
        accounts.restore_account(cash["account_id"])

        # Merge an Opening-Balance-only account and verify total conservation.
        total_before_merge = accounts.get_total_balance()
        merge_result = accounts.delete_account(
            tng["account_id"],
            target_account_id=cimb["account_id"],
        )
        assert merge_result["moved_transaction_count"] == 0
        assert accounts.get_total_balance() == total_before_merge

        rollback_result = migration_down(confirm=True)
        assert rollback_result["status"] == "rolled_back"

        after_rollback_connection = psycopg.connect(test_url)

        try:
            with after_rollback_connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM Transactions
                    WHERE TransactionID = ANY(%s);
                    """,
                    (original_transaction_ids,),
                )
                assert cursor.fetchone()[0] == before["count"]

                cursor.execute("SELECT COUNT(*) FROM Transactions;")
                assert cursor.fetchone()[0] == before["count"] + 1
        finally:
            after_rollback_connection.close()

        print("RESTORE_PHASE1_DUMP: PASSED")
        print("MIGRATION_APPLY: PASSED")
        print("HISTORICAL_TRANSACTIONS_ALL_ASSIGNED:", before["count"])
        print("HISTORICAL_NET_PRESERVED:", before["net"])
        print("TRANSACTION_INSERT_ACCOUNT: PASSED")
        print("TRANSACTION_UPDATE_ACCOUNT: PASSED")
        print("TRANSACTION_DELETE_BALANCE: PASSED")
        print("ANALYTICS_EXTENDED_COLUMNS: PASSED")
        print("ARCHIVE_RESTORE_TOTAL_BALANCE: PASSED")
        print("MERGE_OPENING_BALANCE_ONLY: PASSED")
        print("ROLLBACK_PRESERVES_HISTORY: PASSED")

    finally:
        with admin_connection.cursor() as cursor:
            cursor.execute(
                f'DROP DATABASE IF EXISTS "{test_db_name}" WITH (FORCE);'
            )
        admin_connection.close()
        print("PHASE3_TEST_DATABASE_DROPPED:", test_db_name)


if __name__ == "__main__":
    main()
