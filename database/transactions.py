import psycopg

from database.connection import create_connection


TRANSACTION_SELECT = """
    SELECT
        t.TransactionID,
        t.TransactionType,
        t.Category,
        t.Amount,
        t.TransactionDate,
        t.Description,
        t.AccountID,
        a.AccountName
    FROM Transactions AS t
    LEFT JOIN Accounts AS a
        ON a.AccountID = t.AccountID
"""


def _validate_amount(amount):
    if amount is None or amount <= 0:
        return False

    if len(str(amount).split(".")[-1]) > 2:
        return False

    return True


def insert_transaction(
    transaction_type,
    category,
    amount,
    transaction_date,
    description,
    account_id
):
    if not transaction_type or not category:
        return False

    if not _validate_amount(amount):
        return False

    if not transaction_date:
        return False

    if account_id is None:
        return False

    if description is None:
        description = ""

    sql = """
        INSERT INTO Transactions
            (
                TransactionType,
                Category,
                Amount,
                TransactionDate,
                Description,
                AccountID
            )
        VALUES
            (%s, %s, %s, %s, %s, %s);
    """

    connection = create_connection()

    if connection is None:
        return False

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            sql,
            (
                transaction_type,
                category,
                amount,
                transaction_date,
                description,
                account_id
            )
        )

        connection.commit()
        return True

    except psycopg.Error as error:
        print("Insert failed:", error)
        connection.rollback()
        return False

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()


def get_transactions():
    sql = TRANSACTION_SELECT + """
        ORDER BY t.TransactionDate DESC, t.TransactionID DESC;
    """

    connection = create_connection()

    if connection is None:
        return None

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(sql)

        transactions = cursor.fetchall()

        return transactions

    except psycopg.Error as error:
        print("get_transactions failed:", error)
        return None

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()


def update_transaction(
    transaction_id,
    transaction_type,
    category,
    amount,
    transaction_date,
    description,
    account_id
):
    if not transaction_type or not category:
        return False

    if not _validate_amount(amount):
        return False

    if not transaction_date:
        return False

    if account_id is None:
        return False

    if description is None:
        description = ""

    sql = """
        UPDATE Transactions
        SET
            TransactionType = %s,
            Category        = %s,
            Amount          = %s,
            TransactionDate = %s,
            Description     = %s,
            AccountID       = %s
        WHERE TransactionID = %s;
    """

    connection = create_connection()

    if connection is None:
        return False

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            sql,
            (
                transaction_type,
                category,
                amount,
                transaction_date,
                description,
                account_id,
                transaction_id
            )
        )

        if cursor.rowcount == 0:
            connection.rollback()
            return False

        connection.commit()
        return True

    except psycopg.Error as error:
        print("Update failed:", error)
        connection.rollback()
        return False

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()


def get_transaction_by_id(transaction_id):
    sql = TRANSACTION_SELECT + """
        WHERE t.TransactionID = %s;
    """

    connection = create_connection()

    if connection is None:
        return None

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(sql, (transaction_id,))

        transaction = cursor.fetchone()

        return transaction

    except psycopg.Error as error:
        print("get_transaction_by_id failed:", error)
        return None

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()


def delete_transaction_by_id(transaction_id):
    sql = """
        DELETE
        FROM Transactions
        WHERE TransactionID = %s;
    """

    connection = create_connection()

    if connection is None:
        return False

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(sql, (transaction_id,))

        if cursor.rowcount == 0:
            connection.rollback()
            return False

        connection.commit()
        return True

    except psycopg.Error as error:
        print("Delete failed:", error)
        connection.rollback()
        return False

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()
