from datetime import date, datetime

from database.accounts import get_active_accounts
from database.transactions import insert_transaction
from modules.category import get_category
from modules.function import get_valid_amount, type_text
from modules.transaction_type import get_type

# Account

def get_account_id():
    accounts = get_active_accounts()

    if not accounts:
        type_text(
            "No active accounts are available. Create an account in the "
            "FinTrack Streamlit app first."
        )
        return None

    type_text("Available accounts:")
    for account in accounts:
        print(f"{account['account_id']}. {account['account_name']}")

    valid_ids = {account["account_id"] for account in accounts}

    while True:
        type_text("Please select an account ID: ", newline = False)
        choice = input().strip()

        try:
            account_id = int(choice)
        except ValueError:
            type_text("Invalid account ID. Please try again.")
            continue

        if account_id in valid_ids:
            return account_id

        type_text("Account ID not found. Please try again.")


# Date

def get_date():
    while True:
        try:
            type_text("Please enter transaction date (YYYY-MM-DD, enter to use today's date): ", newline = False)
            transaction_date = input().strip()
            if not transaction_date:
                return date.today()

            parsed_date = datetime.strptime(transaction_date, "%Y-%m-%d").date()
            if parsed_date > date.today():
                type_text("Future dates are not allowed. Please enter a date on or before today.")
                continue
            return parsed_date
            
        except ValueError:
            type_text("Invalid date. Please enter a valid date in YYYY-MM-DD format.")
        


# Description

def get_description():
    type_text("Please enter your description: ", newline = False)
    transaction_description = input().strip()
    return transaction_description


# Add Transaction

def add_transaction():
    transaction_type = get_type()
    category         = get_category(transaction_type)

    if category is None: 
        return

    account_id = get_account_id()
    if account_id is None:
        return
    
    amount           = get_valid_amount("amount")
    transaction_date = get_date()
    description      = get_description()

    type_text("Please review your transaction details:")
    print()

    print("=" * 40)
    print("TRANSACTION CONFIRMATION".center(40))
    print("=" * 40)

    print(f"{'Type:':<20} {transaction_type}")
    print(f"{'Category:':<20} {category}")
    print(f"{'Account ID:':<20} {account_id}")
    print(f"{'Amount:':<20} RM {amount:.2f}")
    print(f"{'Date:':<20} {transaction_date}")
    print(f"{'Description:':<20} {description}")

    print("=" * 40)

    while True:
        type_text("Are you sure you want to save this transaction? (Yes / No)")
        save = input().strip()

        if save.capitalize() == "Yes":
            result = insert_transaction(
                transaction_type,
                category,
                amount, 
                transaction_date,
                description,
                account_id
            )

            if result:
                type_text("Transaction saved successfully!")
            else:
                type_text("Failed to save transaction!")

            break

        elif save.capitalize() == "No":
            type_text("Transaction cancelled!")
            return
        
        else:
            type_text("Please enter 'Yes' or 'No'")
            continue

    
