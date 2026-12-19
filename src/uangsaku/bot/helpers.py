"""Helper murni (tanpa Telegram) biar gampang dites."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

ZONA = ZoneInfo("Asia/Jakarta")

CONTOH = "Contoh: nasi padang 18k"

BANTUAN = (
    "Catat pengeluaran: kirim satu baris, nominal + keterangan.\n\n"
    "Contoh:\n"
    "- nasi padang 18k\n"
    "- kopi ceban\n"
    "- bensin 20rb\n"
    "- 2 noban parkir\n\n"
    "Perintah:\n"
    "/sisa - batas belanja hari ini\n"
    "/bantuan - pesan ini\n"
    "/start - atur ulang uang bulanan & tanggal kiriman\n"
    "/batal - keluar dari pengaturan"
)

BELUM_ATUR = "Kamu belum atur uang bulanan. Ketik /start dulu ya."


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


def today_jakarta() -> date:
    """Tanggal hari ini menurut Asia/Jakarta (bukan jam server)."""
    return datetime.now(ZONA).date()


def format_tercatat(desc: str, amount: int, batas: int, sisa: int) -> str:
    return (
        f"Tercatat: {desc} {format_rupiah(amount)} | "
        f"Batas hari ini: {format_rupiah(batas)} | "
        f"Sisa: {format_rupiah(sisa)}"
    )
def catatan_lewat_batas(batas: int, sisa: int) -> str | None:
    """Kalimat penjelas bila pengeluaran hari ini melewati batas; None kalau masih aman."""
    if sisa >= 0:
        return None
    if batas <= 0:
        return (
            "Jatah belanjamu sampai kiriman berikutnya sudah habis. "
            "Kalau bisa, tahan dulu ya."
        )
    return (
        f"Hari ini sudah lewat batas {format_rupiah(-sisa)}. "
        "Batas hari-hari berikutnya dihitung ulang."
    )