"""Penyimpanan SQLite (stdlib). Path dari env DB_PATH (default uangsaku.db)."""
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date

_SKEMA = """
CREATE TABLE IF NOT EXISTS settings (
    user_id INTEGER PRIMARY KEY,
    budget  INTEGER NOT NULL CHECK (budget > 0),
    payday  INTEGER NOT NULL CHECK (payday BETWEEN 1 AND 31)
);
CREATE TABLE IF NOT EXISTS expenses (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    amount      INTEGER NOT NULL CHECK (amount > 0),
    description TEXT    NOT NULL,
    category    TEXT,
    day         TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_expenses_user_day ON expenses (user_id, day);
"""


@contextmanager
def _koneksi() -> Iterator[sqlite3.Connection]:
    con = sqlite3.connect(os.environ.get("DB_PATH", "uangsaku.db"))
    try:
        con.executescript(_SKEMA)
        with con:  # commit bila sukses, rollback bila error
            yield con
    finally:
        con.close()


def _int_valid(nilai: object) -> bool:
    return isinstance(nilai, int) and not isinstance(nilai, bool)


def save_settings(user_id: int, budget: int, payday: int) -> None:
    if not _int_valid(budget) or budget <= 0:
        raise ValueError("budget harus bilangan bulat > 0")
    if not _int_valid(payday) or not 1 <= payday <= 31:
        raise ValueError("payday harus bilangan bulat 1-31")
    with _koneksi() as con:
        con.execute(
            "INSERT INTO settings (user_id, budget, payday) VALUES (?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET budget = excluded.budget, payday = excluded.payday",
            (user_id, budget, payday),
        )


def get_settings(user_id: int) -> tuple[int, int] | None:
    with _koneksi() as con:
        baris = con.execute(
            "SELECT budget, payday FROM settings WHERE user_id = ?", (user_id,)
        ).fetchone()
    return (baris[0], baris[1]) if baris else None


def add_expense(
    user_id: int, amount: int, desc: str, category: str | None, day: date
) -> None:
    if not _int_valid(amount) or amount <= 0:
        raise ValueError("amount harus bilangan bulat > 0 (rupiah)")
    with _koneksi() as con:
        con.execute(
            "INSERT INTO expenses (user_id, amount, description, category, day) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, amount, desc, category, day.isoformat()),
        )


def spent_between(user_id: int, start: date, end_exclusive: date) -> int:
    """Total pengeluaran start <= day < end_exclusive milik user_id."""
    with _koneksi() as con:
        (total,) = con.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM expenses "
            "WHERE user_id = ? AND day >= ? AND day < ?",
            (user_id, start.isoformat(), end_exclusive.isoformat()),
        ).fetchone()
    return int(total)
def list_user_ids() -> list[int]:
    """user_id yang sudah selesai setup (punya settings), terurut."""
    with _koneksi() as con:
        baris = con.execute("SELECT user_id FROM settings ORDER BY user_id").fetchall()
    return [b[0] for b in baris]


def has_expense_on(user_id: int, day: date) -> bool:
    """True bila user_id punya minimal satu catatan pada tanggal `day`."""
    with _koneksi() as con:
        baris = con.execute(
            "SELECT 1 FROM expenses WHERE user_id = ? AND day = ? LIMIT 1",
            (user_id, day.isoformat()),
        ).fetchone()
    return baris is not None