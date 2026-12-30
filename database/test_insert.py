print("Test file is running...")

from datetime import date

from database.transactions import insert_transaction

result = insert_transaction(
    "Expense",
    "Food",
    15.50,
    date(2026, 12, 28),
    "Test transaction"
)

print("Insert successful!" if result else "Insert failed!")