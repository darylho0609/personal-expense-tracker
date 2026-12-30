# Personal Expense Tracker
# Development Stage: Prototype

# Initialisation

from modules.add_transaction import add_transaction
from modules.function import main_menu, type_text
from modules.view_transactions import view_transactions

# Welcome Screen

print("=" * 40)
print("PERSONAL EXPENSE TRACKER".center(40))
print("=" * 40)

type_text("Welcome to your personal finance system!")
print()


# Main Menu

while True:
    print("=" * 40)
    print("MAIN MENU".center(40))
    print("=" * 40)

    main_menu()

    type_text("Please select an option (1 - 4): ", newline = False)
    choice = input().strip()

    if choice == "1":
        type_text("Loading Add Transaction...")
        add_transaction()
        print()

    elif choice == "2":
        type_text("Loading View Transactions...")
        view_transactions()
        print()

    elif choice == "3":
        type_text("Loading Financial Summary...")
        print("Coming Soon 3.")
        print()

    elif choice == "4":
        type_text("Thank you for using Personal Expense Tracker!")
        break

    else:
        type_text("Invalid Option. Please select again.")

