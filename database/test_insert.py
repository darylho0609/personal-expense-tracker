print("Test file is running...")

from datetime import date

from database.accounts import get_active_accounts
from database.transactions import insert_transaction

accounts = get_active_accounts()

if not accounts:
    print("No active accounts available.")
else:
    result = insert_transaction(
        "Expense",
        "Food",
        15.50,
        date(2026, 12, 28),
        "Test transaction",
        accounts[0]["account_id"]
    )

    print("Insert successful!" if result else "Insert failed!")