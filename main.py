"""
main.py
-------
The user interface (a simple menu in the terminal).
Run this file:  python main.py
"""
# 78506
import database as db
import bank
from account import InsufficientFundsError


def ask_number(prompt, kind=float):
    """Keep asking until the user enters a valid number (no crashes)."""
    while True:
        try:
            return kind(input(prompt))
        except ValueError:
            print("  Invalid number, please try again.")


def create_account_flow():
    print("\n--- Open a New Account ---")
    name = input("Enter your name: ").strip()
    while True:
        acc_type = input("Account type (S = Savings, C = Current): ").strip().upper()
        if acc_type in ("S", "C"):
            break
        print("  Please enter S or C.")
    acc_type = "SAVINGS" if acc_type == "S" else "CURRENT"

    opening = ask_number("Opening deposit amount: ")
    if acc_type == "SAVINGS" and opening < 500:
        print("Savings accounts need a minimum opening balance of 500.")
        return
    pin = ask_number("Choose a 4-digit PIN: ", int)

    acc_num = bank.open_account(name, acc_type, opening, pin)
    print(f"\nAccount created! Your account number is: {acc_num}")
    print("Please write it down — you'll need it to log in.")


def logged_in_menu(account):
    while True:
        print(f"\n--- Welcome, {account.name} ({account.masked_acc_num()}) ---")
        print("1. Check balance")
        print("2. Deposit (credit)")
        print("3. Withdraw (debit)")
        print("4. Transfer to another account")
        print("5. Mini statement (last 10 transactions)")
        print("6. Apply yearly interest (savings only)")
        print("7. Log out")
        choice = input("Choose an option: ").strip()

        try:
            if choice == "1":
                row = db.get_account(account.acc_num)
                print(f"Current balance: {row['balance']:.2f}")

            elif choice == "2":
                amount = ask_number("Amount to deposit: ")
                new_bal = bank.credit(account.acc_num, amount)
                print(f"Deposited {amount:.2f}. New balance: {new_bal:.2f}")

            elif choice == "3":
                amount = ask_number("Amount to withdraw: ")
                new_bal = bank.debit(account.acc_num, amount)
                print(f"Withdrew {amount:.2f}. New balance: {new_bal:.2f}")

            elif choice == "4":
                to_acc = ask_number("Destination account number: ", int)
                amount = ask_number("Amount to transfer: ")
                new_bal = bank.transfer(account.acc_num, to_acc, amount)
                print(f"Transferred {amount:.2f}. Your new balance: {new_bal:.2f}")

            elif choice == "5":
                rows = bank.mini_statement(account.acc_num)
                print(f"\n{'Date/Time':<20} {'Type':<14} {'Amount':>10} {'Balance':>12}")
                print("-" * 60)
                for r in rows:
                    print(f"{r['timestamp']:<20} {r['txn_type']:<14} "
                          f"{r['amount']:>10.2f} {r['balance_after']:>12.2f}")

            elif choice == "6":
                interest, new_bal = bank.apply_interest(account.acc_num)
                print(f"Interest added: {interest:.2f}. New balance: {new_bal:.2f}")

            elif choice == "7":
                print("Logged out.")
                return

            else:
                print("Invalid option.")

        except InsufficientFundsError as e:
            print(f"Transaction declined: {e}")
        except ValueError as e:
            print(f"Error: {e}")


def login_flow():
    acc_num = ask_number("Enter your account number: ", int)
    if db.get_account(acc_num) is None:
        print("Account not found.")
        return
    if db.is_locked(acc_num):
        print("This account is LOCKED due to too many failed PIN attempts.")
        print("Please contact the bank branch to unlock it.")
        return

    for attempt in range(3):
        pin = ask_number("Enter your PIN: ", int)
        account = bank.login(acc_num, pin)
        if account:
            logged_in_menu(account)
            return
        if db.is_locked(acc_num):
            print("Too many failed attempts. Account is now LOCKED.")
            return
        print("Incorrect PIN, try again.")
    print("Login failed.")


def main():
    db.init_db()
    print("=" * 40)
    print("   WELCOME TO PYTHON BANK")
    print("=" * 40)
    while True:
        print("\n1. Open a new account")
        print("2. Log in to your account")
        print("3. Exit")
        choice = input("Choose an option: ").strip()
        if choice == "1":
            create_account_flow()
        elif choice == "2":
            login_flow()
        elif choice == "3":
            print("Thank you for banking with us. Goodbye!")
            break
        else:
            print("Invalid option.")


if __name__ == "__main__":
    main()
