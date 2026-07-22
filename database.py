"""
database.py
-----------
All SQLite work lives here (separation of concerns).
Three tables:
- accounts      : account master data (PIN stored as a SHA-256 hash, never plain text)
- transactions  : every credit/debit/transfer, with timestamps
- audit_log     : append-only security log (logins, failures, lockouts)
"""

import sqlite3
import hashlib
from datetime import datetime

DB_NAME = "bank.db"


def _hash_pin(pin):
    """Never store PINs in plain text. Store a one-way hash instead."""
    return hashlib.sha256(str(pin).encode()).hexdigest()


def get_connection(db_name=DB_NAME):
    conn = sqlite3.connect(db_name)
    conn.row_factory = sqlite3.Row  # lets us access columns by name
    return conn


def init_db(db_name=DB_NAME):
    """Create tables if they don't exist yet."""
    conn = get_connection(db_name)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            acc_num        INTEGER PRIMARY KEY,
            name           TEXT NOT NULL,
            acc_type       TEXT NOT NULL,       -- SAVINGS or CURRENT
            balance        REAL NOT NULL,
            pin_hash       TEXT NOT NULL,
            failed_logins  INTEGER DEFAULT 0,
            locked         INTEGER DEFAULT 0    -- 0 = active, 1 = locked
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            txn_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            acc_num    INTEGER NOT NULL,
            txn_type   TEXT NOT NULL,           -- CREDIT / DEBIT / TRANSFER_IN / TRANSFER_OUT / INTEREST
            amount     REAL NOT NULL,
            balance_after REAL NOT NULL,
            timestamp  TEXT NOT NULL,
            FOREIGN KEY (acc_num) REFERENCES accounts (acc_num)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS audit_log (
            log_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            acc_num   INTEGER,
            event     TEXT NOT NULL,            -- LOGIN_SUCCESS, LOGIN_FAILED, LOCKOUT, etc.
            details   TEXT,
            timestamp TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------- audit log (append-only: we only ever INSERT) ----------

def audit(event, acc_num=None, details="", db_name=DB_NAME):
    conn = get_connection(db_name)
    conn.execute(
        "INSERT INTO audit_log (acc_num, event, details, timestamp) VALUES (?, ?, ?, ?)",
        (acc_num, event, details, _now()),
    )
    conn.commit()
    conn.close()


# ---------- account operations ----------

def create_account(acc_num, name, acc_type, balance, pin, db_name=DB_NAME):
    conn = get_connection(db_name)
    conn.execute(
        "INSERT INTO accounts (acc_num, name, acc_type, balance, pin_hash) "
        "VALUES (?, ?, ?, ?, ?)",
        (acc_num, name, acc_type, balance, _hash_pin(pin)),
    )
    conn.commit()
    conn.close()
    audit("ACCOUNT_CREATED", acc_num, f"type={acc_type}", db_name)


def get_account(acc_num, db_name=DB_NAME):
    conn = get_connection(db_name)
    row = conn.execute(
        "SELECT * FROM accounts WHERE acc_num = ?", (acc_num,)
    ).fetchone()
    conn.close()
    return row  # None if not found


def verify_pin(acc_num, pin, max_attempts=3, db_name=DB_NAME):
    """
    Returns True on success, False on failure.
    Security control: after `max_attempts` consecutive failures,
    the account is locked.
    """
    row = get_account(acc_num, db_name)
    if row is None:
        return False
    if row["locked"]:
        audit("LOGIN_BLOCKED_LOCKED_ACCOUNT", acc_num, db_name=db_name)
        return False

    conn = get_connection(db_name)
    if row["pin_hash"] == _hash_pin(pin):
        conn.execute(
            "UPDATE accounts SET failed_logins = 0 WHERE acc_num = ?", (acc_num,)
        )
        conn.commit()
        conn.close()
        audit("LOGIN_SUCCESS", acc_num, db_name=db_name)
        return True
    else:
        failed = row["failed_logins"] + 1
        locked = 1 if failed >= max_attempts else 0
        conn.execute(
            "UPDATE accounts SET failed_logins = ?, locked = ? WHERE acc_num = ?",
            (failed, locked, acc_num),
        )
        conn.commit()
        conn.close()
        audit("LOGIN_FAILED", acc_num, f"attempt {failed}", db_name)
        if locked:
            audit("ACCOUNT_LOCKED", acc_num, "too many failed PIN attempts", db_name)
        return False


def is_locked(acc_num, db_name=DB_NAME):
    row = get_account(acc_num, db_name)
    return bool(row and row["locked"])


def update_balance(acc_num, new_balance, db_name=DB_NAME):
    conn = get_connection(db_name)
    conn.execute(
        "UPDATE accounts SET balance = ? WHERE acc_num = ?", (new_balance, acc_num)
    )
    conn.commit()
    conn.close()


def record_transaction(acc_num, txn_type, amount, balance_after, db_name=DB_NAME):
    conn = get_connection(db_name)
    conn.execute(
        "INSERT INTO transactions (acc_num, txn_type, amount, balance_after, timestamp) "
        "VALUES (?, ?, ?, ?, ?)",
        (acc_num, txn_type, amount, balance_after, _now()),
    )
    conn.commit()
    conn.close()


def get_transactions(acc_num, limit=10, db_name=DB_NAME):
    conn = get_connection(db_name)
    rows = conn.execute(
        "SELECT * FROM transactions WHERE acc_num = ? "
        "ORDER BY txn_id DESC LIMIT ?",
        (acc_num, limit),
    ).fetchall()
    conn.close()
    return rows
