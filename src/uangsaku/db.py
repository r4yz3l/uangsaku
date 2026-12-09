"""Logika periode kiriman dan Safe-to-Spend. Murni, tanpa telegram dan tanpa DB."""
import calendar
from datetime import date


def _validasi(payday: int) -> None:
    if isinstance(payday, bool) or not isinstance(payday, int) or not 1 <= payday <= 31:
        raise ValueError("payday harus bilangan bulat 1-31")


def _tanggal_kiriman(tahun: int, bulan: int, payday: int) -> date:
    """Tanggal kiriman di bulan tertentu; payday > jumlah hari bulan itu dipotong ke hari terakhir."""
    return date(tahun, bulan, min(payday, calendar.monthrange(tahun, bulan)[1]))


def _geser(tahun: int, bulan: int, selisih: int) -> tuple[int, int]:
    indeks = tahun * 12 + (bulan - 1) + selisih
    return indeks // 12, indeks % 12 + 1


def cycle_start(today: date, payday: int) -> date:
    """Hari kiriman terakhir yang sudah lewat (atau hari ini bila hari ini hari kiriman)."""
    _validasi(payday)
    bulan_ini = _tanggal_kiriman(today.year, today.month, payday)
    if today >= bulan_ini:
        return bulan_ini
    return _tanggal_kiriman(*_geser(today.year, today.month, -1), payday)


def next_payday(today: date, payday: int) -> date:
    """Hari kiriman berikutnya, selalu setelah hari ini (hari ini = kiriman -> bulan depan)."""
    _validasi(payday)
    bulan_ini = _tanggal_kiriman(today.year, today.month, payday)
    if today < bulan_ini:
        return bulan_ini
    return _tanggal_kiriman(*_geser(today.year, today.month, 1), payday)


def safe_to_spend(budget: int, spent_before_today: int, today: date, payday: int) -> int:
    """Batas belanja hari ini = (budget - pengeluaran sebelum hari ini) // jumlah hari.
    Hari ini dihitung, hari kiriman tidak, minimal 1 hari. Hasil boleh negatif."""
    jumlah_hari = max((next_payday(today, payday) - today).days, 1)
    return (budget - spent_before_today) // jumlah_hari