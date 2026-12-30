from modules.function import type_text

# Type

def get_type():
    while True:
        type_text("Please enter your type (Income / Expense): ")
        transaction_type_input = input().strip().capitalize()

        if transaction_type_input == "Income":
            return "Income"

        elif transaction_type_input == "Expense":
            return "Expense"
            
        else:
            type_text("Invalid input. Please enter a valid transaction type.")