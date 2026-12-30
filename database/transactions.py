import psycopg

from database.connection import create_connection


def insert_transaction(
    transaction_type,
    category,
    amount,
    transaction_date,
    description
):
    if not transaction_type or not category:
        return False
    
    if amount is None or amount <= 0:
        return False

    if len(str(amount).split(".")[-1]) > 2:
        return False
    
    if not transaction_date:
        return False
    
    if description is None:
        description = ""

    sql = """
        INSERT INTO Transactions
            (TransactionType, Category, Amount, TransactionDate, Description)
        VALUES
            (%s, %s, %s, %s, %s);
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
                description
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
    
    sql = """
        SELECT *
        FROM Transactions
        ORDER BY TransactionDate DESC;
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
    description
):
    
    if not transaction_type or not category:
        return False

    if amount is None or amount <= 0:
        return False

    if len(str(amount).split(".")[-1]) > 2:
        return False

    sql = """
        UPDATE Transactions
        SET
            TransactionType = %s,
            Category        = %s,
            Amount          = %s,
            TransactionDate = %s,
            Description     = %s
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
                transaction_id
            )
        )

        if cursor.rowcount == 0:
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

    sql = """
        SELECT *
        FROM Transactions
        WHERE TransactionID = %s
    """

    connection = create_connection()

    if connection is None:
        return None

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(sql, (transaction_id,))

        transactions = cursor.fetchone()

        return transactions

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
        WHERE TransactionID = %s
    """

    connection = create_connection()

    if connection is None:
        return False

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(sql, (transaction_id,))

        if cursor.rowcount == 0:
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
    
