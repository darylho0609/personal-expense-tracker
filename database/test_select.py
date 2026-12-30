from database.transactions import get_transactions

transactions = get_transactions()

if transactions is not None:
    print("Transactions retrieved successfully!")

    for transaction in transactions:
        print(transaction)

else:
    print("Failed to retrieve transactions!")