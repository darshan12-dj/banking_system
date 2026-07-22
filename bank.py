"""
bank.py
-------
The "service layer": business logic that connects the account classes
(account.py) with the database (database.py).
main.py should only talk to this file, never to the database directly.
"""

import random

import database as db
from account import SavingsAccount, CurrentAccount, InsufficientFundsError


def _row_to_account(row):
    """Convert a database row into the right account object (SAVINGS/CURRENT)."""
    if row["acc_type"] == "SAVINGS":
        return SavingsAccount(row["acc_num"], row["name"], row["balance"])
    return CurrentAccount(row["acc_num"], row["name"], row["balance"])


def open_account(name, acc_type, opening_balance, pin):
    """Create a new account with a random, unused 5-digit account number."""
    while True:
        acc_num = random.randint(10000, 99999)
        if db.get_account(acc_num) is None:
            break
    db.create_account(acc_num, name, acc_type, opening_balance, pin)
    db.record_transaction(acc_num, "OPENING", opening_balance, opening_balance)
    return acc_num


def login(acc_num, pin):
    """Returns an account object on success, or None on failure/lockout."""
    if db.is_locked(acc_num):
        return None
    if not db.verify_pin(acc_num, pin):
        return None
    return _row_to_account(db.get_account(acc_num))


def credit(acc_num, amount):
    account = _row_to_account(db.get_account(acc_num))
    new_balance = account.credit(amount)
    db.update_balance(acc_num, new_balance)
    db.record_transaction(acc_num, "CREDIT", amount, new_balance)
    db.audit("CREDIT", acc_num, f"amount={amount}")
    return new_balance


def debit(acc_num, amount):
    account = _row_to_account(db.get_account(acc_num))
    new_balance = account.debit(amount)  # may raise InsufficientFundsError
    db.update_balance(acc_num, new_balance)
    db.record_transaction(acc_num, "DEBIT", amount, new_balance)
    db.audit("DEBIT", acc_num, f"amount={amount}")
    return new_balance


def transfer(from_acc, to_acc, amount):
    """
    Move money between two accounts.
    We debit FIRST; if that fails, nothing is credited (basic atomicity).
    """
    if db.get_account(to_acc) is None:
        raise ValueError("Destination account does not exist.")

    sender = _row_to_account(db.get_account(from_acc))
    new_sender_balance = sender.debit(amount)  # raises if not allowed

    receiver = _row_to_account(db.get_account(to_acc))
    new_receiver_balance = receiver.credit(amount)

    db.update_balance(from_acc, new_sender_balance)
    db.update_balance(to_acc, new_receiver_balance)
    db.record_transaction(from_acc, "TRANSFER_OUT", amount, new_sender_balance)
    db.record_transaction(to_acc, "TRANSFER_IN", amount, new_receiver_balance)
    db.audit("TRANSFER", from_acc, f"to={to_acc} amount={amount}")
    return new_sender_balance


def apply_interest(acc_num):
    """Only works for savings accounts."""
    account = _row_to_account(db.get_account(acc_num))
    if not isinstance(account, SavingsAccount):
        raise ValueError("Interest applies to savings accounts only.")
    interest = account.add_interest()
    db.update_balance(acc_num, account.balance)
    db.record_transaction(acc_num, "INTEREST", interest, account.balance)
    return interest, account.balance


def mini_statement(acc_num, limit=10):
    return db.get_transactions(acc_num, limit)
