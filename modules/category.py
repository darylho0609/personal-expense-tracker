from modules.function import type_text

# Income

income_categories = [
    "Allowance",
    "Salary",
    "Scholarship"
]


def income_category_menu():
    for index, category in enumerate(income_categories, start = 1):
        print(f"{index}. {category}")
    
    print("A. Add new income category")
    print("B. Back")


def add_income_category():
    while True:
        type_text("Please enter a new income category (or B to cancel): ", newline = False)
        new_income_category = input().strip().title()

        if not new_income_category:
            type_text("Invalid input. Please enter a valid income category.")
            continue

        elif new_income_category in income_categories:
            type_text("This category already exists. Please enter a different category.")
            continue

        elif new_income_category.upper() == "B":
            break

        else:
            income_categories.append(new_income_category)
            break


def get_income_category():
    while True:
        income_category_menu()

        type_text(f"Please select an income category (1 - {len(income_categories)}, A or B): ", newline = False)
        income_category = input().strip()

        if income_category.isdigit():
            income_category = int(income_category)

            if 1 <= income_category <= len(income_categories):
                return income_categories[income_category - 1]
            else:
                type_text("Category does not exist. Please select a valid income category.")
        
        elif income_category.upper() == "A":
            add_income_category()

        elif income_category.upper() == "B":
            return None

        else:
            type_text("Invalid input. Please select a valid option.")


# Expense

expense_categories = [
    "Food",
    "Beverage",
    "Transportation",
    "Education",
    "Entertainment",
    "Shopping"
]


def expense_category_menu():
    for index, category in enumerate(expense_categories, start = 1):
        print(f"{index}. {category}")
    
    print("A. Add new category")
    print("B. Back")


def add_expense_category():
    while True:
        type_text("Please enter a new expense category (or B to cancel): ", newline = False)

        new_expense_category = input().strip().title()

        if not new_expense_category:
            type_text("Invalid input. Please enter a valid expense category.")
            continue

        elif new_expense_category in expense_categories:
            type_text("This category already exists. Please enter a different category.")
            continue

        elif new_expense_category.upper() == "B":
            break

        else:
            expense_categories.append(new_expense_category)
            break


def get_expense_category():
    while True:
        expense_category_menu()

        type_text(f"Please select an expense category (1 - {len(expense_categories)}, A or B): ", newline = False)
        expense_category = input().strip()

        if expense_category.isdigit():
            expense_category = int(expense_category)

            if 1 <= expense_category <= len(expense_categories):
                return expense_categories[expense_category - 1]

            else:
                type_text("Category does not exist. Please select a valid expense category.")

        elif expense_category.upper() == "A":
            add_expense_category()

        elif expense_category.upper() == "B":
            return None

        else:
            type_text("Invalid input. Please select a valid option.")


# Category

def get_category(transaction_type):
    if transaction_type == "Income":
        return get_income_category()

    elif transaction_type == "Expense":
        return get_expense_category()
