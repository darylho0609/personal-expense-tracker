"""Account CRUD and balance queries for FinTrack multi-account support.

Balances are intentionally calculated from OpeningBalance plus Transactions
rather than stored as a mutable balance column. This keeps edits, deletes and
account transfers of transactions consistent without a separate balance
synchronisation step.
"""

from decimal import Decimal, InvalidOperation

import psycopg

from database.connection import create_connection

ACCOUNT_TYPES = (
    "Cash",
    "Bank",
    "E-Wallet",
    "Credit",
    "Other",
)

MONEY_QUANTUM = Decimal("0.01")
MAX_MONEY = Decimal("9999999999.99")


class AccountError(Exception):
    """Base class for account operations."""


class AccountValidationError(AccountError):
    """Raised when account input is invalid."""


class AccountNameConflictError(AccountError):
    """Raised when an active account name is already in use."""


class AccountNotFoundError(AccountError):
    """Raised when an account does not exist."""


class AccountInUseError(AccountError):
    """Raised when an account cannot be deleted because it has history."""


def _connect():
    connection = create_connection()

    if connection is None:
        raise AccountError("Unable to connect to the database.")

    return connection


def normalize_account_name(account_name):
    if account_name is None:
        raw_name = ""
    else:
        raw_name = str(account_name)

    cleaned_name = raw_name.strip()

    if not cleaned_name:
        raise AccountValidationError("Account name is required.")

    if len(cleaned_name) > 50:
        raise AccountValidationError(
            "Account name must be 50 characters or fewer."
        )

    return cleaned_name


def normalize_account_type(account_type):
    if account_type is None or str(account_type).strip() == "":
        return "Other"

    cleaned_type = str(account_type).strip()

    if cleaned_type not in ACCOUNT_TYPES:
        raise AccountValidationError(
            f"Account type must be one of: {', '.join(ACCOUNT_TYPES)}."
        )

    return cleaned_type


def to_money(value, field_name="Amount"):
    if isinstance(value, Decimal):
        amount = value
    else:
        try:
            amount = Decimal(str(value).strip())
        except (InvalidOperation, ValueError) as error:
            raise AccountValidationError(
                f"{field_name} must be a valid amount."
            ) from error

    if not amount.is_finite():
        raise AccountValidationError(
            f"{field_name} must be a finite amount."
        )

    exponent = amount.as_tuple().exponent

    if isinstance(exponent, int) and exponent < -2:
        raise AccountValidationError(
            f"{field_name} cannot have more than two decimal places."
        )

    if amount > MAX_MONEY or amount < -MAX_MONEY:
        raise AccountValidationError(
            f"{field_name} is outside the supported range."
        )

    return amount.quantize(MONEY_QUANTUM)


def _account_from_row(row):
    if row is None:
        return None

    return {
        "account_id": row[0],
        "account_name": row[1],
        "account_type": row[2],
        "opening_balance": row[3],
        "is_active": row[4],
        "created_at": row[5],
        "updated_at": row[6],
    }


def _balance_from_row(row):
    if row is None:
        return None

    return {
        "account_id": row[0],
        "account_name": row[1],
        "account_type": row[2],
        "opening_balance": row[3],
        "is_active": row[4],
        "transaction_count": row[5],
        "total_income": row[6],
        "total_expense": row[7],
        "transaction_net": row[8],
        "current_balance": row[9],
    }


_ACCOUNT_COLUMNS = """
    AccountID,
    AccountName,
    AccountType,
    OpeningBalance,
    IsActive,
    CreatedAt,
    UpdatedAt
"""


def create_account(account_name, opening_balance=0, account_type="Other"):
    name = normalize_account_name(account_name)
    opening = to_money(opening_balance, "Opening balance")
    account_type = normalize_account_type(account_type)

    connection = _connect()
    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            f"""
            INSERT INTO Accounts (
                AccountName,
                AccountType,
                OpeningBalance,
                IsActive
            )
            VALUES (%s, %s, %s, TRUE)
            RETURNING {_ACCOUNT_COLUMNS};
            """,
            (name, account_type, opening),
        )

        account = _account_from_row(cursor.fetchone())
        connection.commit()
        return account

    except psycopg.errors.UniqueViolation as error:
        connection.rollback()
        raise AccountNameConflictError(
            f"An active account named '{name}' already exists."
        ) from error

    except psycopg.Error as error:
        connection.rollback()
        print("create_account failed:", error)
        raise AccountError("Failed to create account.") from error

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def get_accounts(include_inactive=False):
    connection = create_connection()

    if connection is None:
        return None

    cursor = None

    try:
        cursor = connection.cursor()

        sql = f"""
            SELECT {_ACCOUNT_COLUMNS}
            FROM Accounts
        """

        if not include_inactive:
            sql += " WHERE IsActive = TRUE"

        sql += """
            ORDER BY
                IsActive DESC,
                LOWER(BTRIM(AccountName)),
                AccountID;
        """

        cursor.execute(sql)
        rows = cursor.fetchall()

        return [_account_from_row(row) for row in rows]

    except psycopg.Error as error:
        print("get_accounts failed:", error)
        return None

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def get_active_accounts():
    return get_accounts(include_inactive=False)


def get_account_by_id(account_id):
    try:
        account_id = int(account_id)
    except (TypeError, ValueError) as error:
        raise AccountValidationError("Invalid account ID.") from error

    connection = create_connection()

    if connection is None:
        return None

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            f"""
            SELECT {_ACCOUNT_COLUMNS}
            FROM Accounts
            WHERE AccountID = %s;
            """,
            (account_id,),
        )

        return _account_from_row(cursor.fetchone())

    except psycopg.Error as error:
        print("get_account_by_id failed:", error)
        return None

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def find_active_account_by_name(account_name, exclude_account_id=None):
    name = normalize_account_name(account_name)

    connection = create_connection()

    if connection is None:
        return None

    cursor = None

    try:
        cursor = connection.cursor()

        sql = f"""
            SELECT {_ACCOUNT_COLUMNS}
            FROM Accounts
            WHERE IsActive = TRUE
              AND LOWER(BTRIM(AccountName)) = LOWER(%s)
        """
        parameters = [name]

        if exclude_account_id is not None:
            sql += " AND AccountID <> %s"
            parameters.append(int(exclude_account_id))

        sql += " LIMIT 1;"

        cursor.execute(sql, parameters)
        return _account_from_row(cursor.fetchone())

    except psycopg.Error as error:
        print("find_active_account_by_name failed:", error)
        return None

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def update_account(
    account_id,
    account_name,
    opening_balance,
    account_type="Other",
):
    try:
        account_id = int(account_id)
    except (TypeError, ValueError) as error:
        raise AccountValidationError("Invalid account ID.") from error

    name = normalize_account_name(account_name)
    opening = to_money(opening_balance, "Opening balance")
    account_type = normalize_account_type(account_type)

    existing = get_account_by_id(account_id)

    if existing is None:
        raise AccountNotFoundError(
            f"Account ID {account_id} was not found."
        )

    if existing["is_active"]:
        conflict = find_active_account_by_name(
            name,
            exclude_account_id=account_id,
        )

        if conflict is not None:
            raise AccountNameConflictError(
                f"An active account named '{name}' already exists."
            )

    connection = _connect()
    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            f"""
            UPDATE Accounts
            SET
                AccountName    = %s,
                AccountType    = %s,
                OpeningBalance = %s,
                UpdatedAt      = NOW()
            WHERE AccountID = %s
            RETURNING {_ACCOUNT_COLUMNS};
            """,
            (name, account_type, opening, account_id),
        )

        row = cursor.fetchone()

        if row is None:
            connection.rollback()
            raise AccountNotFoundError(
                f"Account ID {account_id} was not found."
            )

        account = _account_from_row(row)
        connection.commit()
        return account

    except psycopg.errors.UniqueViolation as error:
        connection.rollback()
        raise AccountNameConflictError(
            f"An active account named '{name}' already exists."
        ) from error

    except psycopg.Error as error:
        connection.rollback()
        print("update_account failed:", error)
        raise AccountError("Failed to update account.") from error

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def set_account_active(account_id, is_active):
    try:
        account_id = int(account_id)
    except (TypeError, ValueError) as error:
        raise AccountValidationError("Invalid account ID.") from error

    account = get_account_by_id(account_id)

    if account is None:
        raise AccountNotFoundError(
            f"Account ID {account_id} was not found."
        )

    if is_active and not account["is_active"]:
        conflict = find_active_account_by_name(
            account["account_name"],
            exclude_account_id=account_id,
        )

        if conflict is not None:
            raise AccountNameConflictError(
                "Cannot restore archived account "
                f"'{account['account_name']}' because an active account named "
                f"'{conflict['account_name']}' already exists. Rename one "
                "account or merge the archived account into the active one."
            )

    connection = _connect()
    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE Accounts
            SET IsActive = %s,
                UpdatedAt = NOW()
            WHERE AccountID = %s
            RETURNING AccountID;
            """,
            (bool(is_active), account_id),
        )

        if cursor.fetchone() is None:
            connection.rollback()
            raise AccountNotFoundError(
                f"Account ID {account_id} was not found."
            )

        connection.commit()
        return get_account_by_id(account_id)

    except psycopg.errors.UniqueViolation as error:
        connection.rollback()
        raise AccountNameConflictError(
            "An active account with this name already exists."
        ) from error

    except psycopg.Error as error:
        connection.rollback()
        print("set_account_active failed:", error)
        raise AccountError("Failed to update account status.") from error

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def archive_account(account_id):
    return set_account_active(account_id, False)


def restore_account(account_id):
    return set_account_active(account_id, True)


def count_transactions_for_account(account_id):
    try:
        account_id = int(account_id)
    except (TypeError, ValueError) as error:
        raise AccountValidationError("Invalid account ID.") from error

    connection = create_connection()

    if connection is None:
        return None

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM Transactions
            WHERE AccountID = %s;
            """,
            (account_id,),
        )

        return int(cursor.fetchone()[0])

    except psycopg.Error as error:
        print("count_transactions_for_account failed:", error)
        return None

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def get_account_balances(include_inactive=True):
    connection = create_connection()

    if connection is None:
        return None

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                a.AccountID,
                a.AccountName,
                a.AccountType,
                a.OpeningBalance,
                a.IsActive,
                COUNT(t.TransactionID) AS TransactionCount,
                COALESCE(
                    SUM(CASE WHEN t.TransactionType = 'Income'
                             THEN t.Amount ELSE 0 END),
                    0
                ) AS TotalIncome,
                COALESCE(
                    SUM(CASE WHEN t.TransactionType = 'Expense'
                             THEN t.Amount ELSE 0 END),
                    0
                ) AS TotalExpense,
                COALESCE(
                    SUM(
                        CASE
                            WHEN t.TransactionType = 'Income' THEN t.Amount
                            WHEN t.TransactionType = 'Expense' THEN -t.Amount
                            ELSE 0
                        END
                    ),
                    0
                ) AS TransactionNet,
                a.OpeningBalance + COALESCE(
                    SUM(
                        CASE
                            WHEN t.TransactionType = 'Income' THEN t.Amount
                            WHEN t.TransactionType = 'Expense' THEN -t.Amount
                            ELSE 0
                        END
                    ),
                    0
                ) AS CurrentBalance
            FROM Accounts AS a
            LEFT JOIN Transactions AS t
                ON t.AccountID = a.AccountID
            WHERE (%s = TRUE OR a.IsActive = TRUE)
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
            """,
            (bool(include_inactive),),
        )

        rows = cursor.fetchall()
        return [_balance_from_row(row) for row in rows]

    except psycopg.Error as error:
        print("get_account_balances failed:", error)
        return None

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def get_total_balance(include_inactive=True):
    balances = get_account_balances(include_inactive=include_inactive)

    if balances is None:
        return None

    total = Decimal("0.00")

    for balance in balances:
        total += balance["current_balance"]

    return total.quantize(MONEY_QUANTUM)


def merge_accounts(source_account_id, target_account_id):
    try:
        source_id = int(source_account_id)
        target_id = int(target_account_id)
    except (TypeError, ValueError) as error:
        raise AccountValidationError("Invalid source or target account ID.") from error

    if source_id == target_id:
        raise AccountValidationError(
            "Source and destination accounts must be different."
        )

    connection = _connect()
    cursor = None

    try:
        cursor = connection.cursor()

        # Lock both rows in a stable order to avoid merge deadlocks.
        cursor.execute(
            """
            SELECT AccountID, AccountName, OpeningBalance, IsActive
            FROM Accounts
            WHERE AccountID = ANY(%s)
            ORDER BY AccountID
            FOR UPDATE;
            """,
            ([source_id, target_id],),
        )

        locked_rows = {row[0]: row for row in cursor.fetchall()}
        source = locked_rows.get(source_id)
        target = locked_rows.get(target_id)

        if source is None:
            raise AccountNotFoundError(
                f"Source account ID {source_id} was not found."
            )

        if target is None:
            raise AccountNotFoundError(
                f"Destination account ID {target_id} was not found."
            )

        if not target[3]:
            raise AccountValidationError(
                "The destination account must be active."
            )

        source_opening = source[2]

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
        total_before = cursor.fetchone()[0]

        cursor.execute(
            "SELECT COUNT(*) FROM Transactions WHERE AccountID = %s;",
            (source_id,),
        )
        moved_transaction_count = int(cursor.fetchone()[0])

        cursor.execute(
            """
            UPDATE Transactions
            SET AccountID = %s
            WHERE AccountID = %s;
            """,
            (target_id, source_id),
        )

        if cursor.rowcount != moved_transaction_count:
            raise AccountError(
                "Transaction reassignment count did not match. "
                "The merge was rolled back."
            )

        # Move the source opening balance into the destination so the total
        # balance remains unchanged after the source account is deleted.
        cursor.execute(
            """
            UPDATE Accounts
            SET OpeningBalance = OpeningBalance + %s,
                UpdatedAt = NOW()
            WHERE AccountID = %s;
            """,
            (source_opening, target_id),
        )

        cursor.execute(
            "DELETE FROM Accounts WHERE AccountID = %s;",
            (source_id,),
        )

        if cursor.rowcount != 1:
            raise AccountError(
                "Source account could not be deleted after merging. "
                "The merge was rolled back."
            )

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
        total_after = cursor.fetchone()[0]

        if total_before != total_after:
            raise AccountError(
                "Account merge reconciliation failed. The merge was rolled back."
            )

        connection.commit()

        return {
            "source_account_id": source_id,
            "source_account_name": source[1],
            "target_account_id": target_id,
            "target_account_name": target[1],
            "moved_transaction_count": moved_transaction_count,
            "merged_opening_balance": source_opening,
            "total_before": total_before,
            "total_after": total_after,
        }

    except AccountError:
        connection.rollback()
        raise

    except psycopg.Error as error:
        connection.rollback()
        print("merge_accounts failed:", error)
        raise AccountError("Failed to merge accounts.") from error

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def delete_account(account_id, target_account_id=None):
    try:
        account_id = int(account_id)
    except (TypeError, ValueError) as error:
        raise AccountValidationError("Invalid account ID.") from error

    account = get_account_by_id(account_id)

    if account is None:
        raise AccountNotFoundError(
            f"Account ID {account_id} was not found."
        )

    transaction_count = count_transactions_for_account(account_id)

    if transaction_count is None:
        raise AccountError("Unable to count account transactions.")

    # If a destination is supplied, always merge so a non-zero Opening
    # Balance is transferred even when the account has no transactions.
    if target_account_id is not None:
        return merge_accounts(account_id, target_account_id)

    if transaction_count > 0:
        raise AccountInUseError(
            f"Account '{account['account_name']}' has "
            f"{transaction_count} transaction(s). Choose another account "
            "to move them into before deleting this account."
        )

    if account["opening_balance"] != 0:
        raise AccountInUseError(
            f"Account '{account['account_name']}' has an Opening Balance of "
            f"RM {account['opening_balance']:.2f}. Choose another account to "
            "move the balance into before deleting this account."
        )

    connection = _connect()
    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM Accounts WHERE AccountID = %s;",
            (account_id,),
        )

        if cursor.rowcount == 0:
            connection.rollback()
            raise AccountNotFoundError(
                f"Account ID {account_id} was not found."
            )

        connection.commit()

        return {
            "deleted": True,
            "account_id": account_id,
            "account_name": account["account_name"],
        }

    except psycopg.errors.ForeignKeyViolation as error:
        connection.rollback()
        raise AccountInUseError(
            "This account is still referenced by transactions and cannot be "
            "deleted directly."
        ) from error

    except psycopg.Error as error:
        connection.rollback()
        print("delete_account failed:", error)
        raise AccountError("Failed to delete account.") from error

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()
