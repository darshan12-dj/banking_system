"""
test_bank.py
------------
Unit tests. Run with:  pytest test_bank.py -v
These test the account rules WITHOUT touching the real database.
"""

import pytest
from account import (
    SavingsAccount,
    CurrentAccount,
    InsufficientFundsError,
)


def test_credit_increases_balance():
    acc = SavingsAccount(11111, "Test", 1000)
    acc.credit(500)
    assert acc.balance == 1500


def test_credit_rejects_zero_or_negative():
    acc = SavingsAccount(11111, "Test", 1000)
    with pytest.raises(ValueError):
        acc.credit(0)
    with pytest.raises(ValueError):
        acc.credit(-50)


def test_savings_minimum_balance_enforced():
    acc = SavingsAccount(11111, "Test", 1000)
    # withdrawing 600 would leave 400 < minimum 500 -> must be rejected
    with pytest.raises(InsufficientFundsError):
        acc.debit(600)
    # balance must be unchanged after a rejected debit
    assert acc.balance == 1000


def test_savings_can_withdraw_down_to_minimum():
    acc = SavingsAccount(11111, "Test", 1000)
    acc.debit(500)  # leaves exactly 500, allowed
    assert acc.balance == 500


def test_current_overdraft_allowed_within_limit():
    acc = CurrentAccount(22222, "Test", 1000)
    acc.debit(5000)  # goes to -4000, within the 10000 overdraft limit
    assert acc.balance == -4000


def test_current_overdraft_limit_enforced():
    acc = CurrentAccount(22222, "Test", 1000)
    with pytest.raises(InsufficientFundsError):
        acc.debit(12_000)  # would go to -11000, past the limit


def test_interest_calculation():
    acc = SavingsAccount(11111, "Test", 1000)
    interest = acc.add_interest()
    assert interest == pytest.approx(40.0)      # 4% of 1000
    assert acc.balance == pytest.approx(1040.0)


def test_masked_account_number():
    acc = SavingsAccount(12345, "Test", 1000)
    assert acc.masked_acc_num() == "****2345"
