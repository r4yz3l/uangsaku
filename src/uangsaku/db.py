from datetime import date

_settings: dict[int, tuple[int, int]] = {}
_expenses: list[tuple[int, int, str, str | None, date]] = []

def save_settings(user_id: int, budget: int, payday: int) -> None:
    _settings[user_id] = (budget, payday)

def get_settings(user_id: int) -> tuple[int, int] | None:
    return _settings.get(user_id)

def add_expense(user_id: int, amount: int, desc: str,
                category: str | None, day: date) -> None:
    _expenses.append((user_id, amount, desc, category, day))

def spent_between(user_id: int, start: date, end: date) -> int:
    """Total pengeluaran start <= day < end."""
    return sum(a for u, a, _, _, d in _expenses if u == user_id and start <= d < end)