from database.transactions import get_transactions


def view_transactions():

    transactions = get_transactions()

    if transactions is None:
        print("Failed to retrieve transactions!")
        return

    if not transactions:
        print("No transactions found.")
        return

    print("=" * 84)
    print("TRANSACTION HISTORY".center(84))
    print("=" * 84)

    print(
        f"{'ID':<6}"
        f"{'TYPE':<12}"
        f"{'CATEGORY':<18}"
        f"{'AMOUNT':<14} "
        f"{'DATE':<14}"
        f"{'DESCRIPTION':<20}"
    )

    print("-" * 84)
    print(f"Total Transactions: {len(transactions)}")

    for transaction in transactions:

        print(
            f"{transaction[0]:<6}"
            f"{transaction[1]:<12}"
            f"{transaction[2]:<18}"
            f"{transaction[3]:>14.2f}  "
            f"{str(transaction[4]):<14}"  # noqa: RUF010
            f"{transaction[5]:<20}"
        )

