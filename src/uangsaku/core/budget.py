from datetime import date


def next_payday(today: date, payday: int) -> date:
    """Kiriman berikutnya, SELALU setelah today. payday 1-31, clamp di bulan pendek."""
    return today  # TODO (Anggota 3)


def cycle_start(today: date, payday: int) -> date:
    """Kiriman terakhir (hari ini kalau hari ini tanggal kiriman)."""
    return today  # TODO (Anggota 3)


def safe_to_spend(budget: int, spent_before_today: int, today: date, payday: int) -> int:
    """(budget - spent_before_today) / hari sampai kiriman. Hari ini dihitung, hari kiriman tidak."""
    return (budget - spent_before_today) // 30  # TODO (Anggota 3)