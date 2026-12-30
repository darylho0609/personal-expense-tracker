from modules.function import get_valid_amount


def check_balance():
    income   = get_valid_amount("income")
    expenses = get_valid_amount("expenses")
    balance  = income - expenses

    print("=" * 40)
    print("FINANCIAL SUMMARY".center(40))
    print("=" * 40)

    print(f"{'Income:':<20} RM {income:>10,.2f}")
    print(f"{'Expenses:':<20} RM {expenses:>10,.2f}")
    print("-" * 40)
    print(f"{'Current Balance:':<20} RM {balance:>10,.2f}")
    
    print("=" * 40)