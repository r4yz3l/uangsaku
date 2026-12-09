"""Helper murni (tanpa Telegram) biar gampang dites."""

from __future__ import annotations


def format_rupiah(amount: int) -> str:
    """18000 -> 'Rp18.000'; negatif -> '-Rp5.000'."""
    sign = "-" if amount < 0 else ""
    return f"{sign}Rp{abs(amount):,}".replace(",", ".")


def parse_positive_int(text: str) -> int | None:
    """Ambil bilangan bulat > 0 dari input user. '1.500.000' / 'Rp1500000' -> int.

    Return None kalau bukan angka valid atau <= 0.
    """
    cleaned = text.strip().lower().removeprefix("rp").replace(".", "").replace(" ", "")
    if not cleaned.isdigit():
        return None
    value = int(cleaned)
    return value if value > 0 else None
