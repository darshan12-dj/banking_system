"""
account.py
----------
Defines the account classes. Demonstrates INHERITANCE:
- BankAccount is the parent (base) class
- SavingsAccount and CurrentAccount are child classes with their own rules
"""


class InsufficientFundsError(Exception):
    """Raised when a debit would break the account's balance rules."""
    pass


class BankAccount:
    """Base class for all account types."""

    ACCOUNT_TYPE = "GENERIC"

    def __init__(self, acc_num, name, balance=0.0):
        self.acc_num = acc_num
        self.name = name
        self.balance = float(balance)

    def credit(self, amount):
        """Add money to the account. Returns the new balance."""
        if amount <= 0:
            raise ValueError("Credit amount must be greater than zero.")
        self.balance += amount
        return self.balance

    def debit(self, amount):
        """Remove money from the account. Child classes add extra rules."""
        if amount <= 0:
            raise ValueError("Debit amount must be greater than zero.")
        if amount > self.balance:
            raise InsufficientFundsError(
                f"Insufficient funds: balance is {self.balance:.2f}"
            )
        self.balance -= amount
        return self.balance

    def masked_acc_num(self):
        """Security control: show only the last 4 digits (e.g., ****2345)."""
        s = str(self.acc_num)
        return "****" + s[-4:]

    def __str__(self):
        return (f"[{self.ACCOUNT_TYPE}] {self.masked_acc_num()} | "
                f"{self.name} | Balance: {self.balance:.2f}")


class SavingsAccount(BankAccount):
    """Savings account: must keep a minimum balance, earns interest."""

    ACCOUNT_TYPE = "SAVINGS"
    MINIMUM_BALANCE = 500.0
    INTEREST_RATE = 0.04  # 4% per year

    def debit(self, amount):
        if amount <= 0:
            raise ValueError("Debit amount must be greater than zero.")
        if self.balance - amount < self.MINIMUM_BALANCE:
            raise InsufficientFundsError(
                f"Savings accounts must keep a minimum balance of "
                f"{self.MINIMUM_BALANCE:.2f}. "
                f"Maximum you can withdraw: {self.balance - self.MINIMUM_BALANCE:.2f}"
            )
        self.balance -= amount
        return self.balance

    def add_interest(self):
        """Apply yearly interest and return the interest amount earned."""
        interest = self.balance * self.INTEREST_RATE
        self.balance += interest
        return interest


class CurrentAccount(BankAccount):
    """Current (checking) account: no interest, but has an overdraft limit."""

    ACCOUNT_TYPE = "CURRENT"
    OVERDRAFT_LIMIT = 10_000.0  # can go negative up to this amount

    def debit(self, amount):
        if amount <= 0:
            raise ValueError("Debit amount must be greater than zero.")
        if self.balance - amount < -self.OVERDRAFT_LIMIT:
            raise InsufficientFundsError(
                f"Overdraft limit exceeded. You can withdraw at most "
                f"{self.balance + self.OVERDRAFT_LIMIT:.2f}"
            )
        self.balance -= amount
        return self.balance
