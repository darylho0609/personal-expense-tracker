import time
from decimal import Decimal, InvalidOperation


def type_text(text, delay = 0.05, newline = True):
    for letter in text:
        print(letter, end = "", flush = True)
        time.sleep(delay)
    
    if newline:
        print()


def get_valid_amount(name):
    while True:
        try:
            type_text(f"Please enter your {name.lower()}: ", newline = False)
            amount = Decimal(input())
        
            if not amount.is_finite():
                type_text("Invalid amount. Please enter a finite number.")
            
            elif amount < 0:
                type_text(f"Invalid amount. {name.capitalize()} cannot be negative.")
            
            else:
                return amount
            
        except InvalidOperation:
            type_text("Invalid input. Please enter a valid amount.")


def main_menu():
    print("1. Add Transaction")
    print("2. View Transactions")
    print("3. Financial Summary")
    print("4. Exit")
    print()