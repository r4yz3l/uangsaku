"""Tes Story 2 (pengaturan + DB) dan Story 3 (Safe-to-Spend). Ditulis lebih dulu dari kodenya."""
from datetime import date

import pytest

from uangsaku import db
from uangsaku.core.budget import cycle_start, next_payday, safe_to_spend


# ---------- next_payday & cycle_start ----------
@pytest.mark.parametrize(
    ("today", "payday", "berikutnya", "mulai"),
    [
        (date(2026, 12, 10), 25, date(2026, 12, 25), date(2026, 11, 25)),
        (date(2026, 12, 20), 5, date(2027, 1, 5), date(2026, 12, 5)),    # Desember -> Januari
        (date(2026, 12, 31), 5, date(2027, 1, 5), date(2026, 12, 5)),
        (date(2026, 12, 5), 5, date(2027, 1, 5), date(2026, 12, 5)),     # hari ini = kiriman
        (date(2026, 12, 4), 5, date(2026, 12, 5), date(2026, 11, 5)),    # kiriman besok
        (date(2026, 4, 10), 31, date(2026, 4, 30), date(2026, 3, 31)),   # bulan 30 hari -> clamp
        (date(2027, 2, 10), 31, date(2027, 2, 28), date(2027, 1, 31)),   # Februari biasa
        (date(2028, 2, 10), 31, date(2028, 2, 29), date(2028, 1, 31)),   # Februari kabisat
        (date(2027, 1, 31), 31, date(2027, 2, 28), date(2027, 1, 31)),   # kiriman tgl 31, hari ini 31
        (date(2027, 2, 28), 31, date(2027, 3, 31), date(2027, 2, 28)),   # kiriman di-clamp, hari ini = kiriman
    ],
)
def test_next_payday_dan_cycle_start(today, payday, berikutnya, mulai):
    assert next_payday(today, payday) == berikutnya
    assert cycle_start(today, payday) == mulai


@pytest.mark.parametrize("payday", [0, 32, -1])
def test_payday_tidak_valid(payday):
    with pytest.raises(ValueError):
        next_payday(date(2026, 12, 1), payday)
    with pytest.raises(ValueError):
        cycle_start(date(2026, 12, 1), payday)


# ---------- safe_to_spend ----------
@pytest.mark.parametrize(
    ("budget", "spent", "today", "payday", "harapan"),
    [
        # 3 skenario hitung manual
        (1_500_000, 300_000, date(2026, 12, 10), 25, 80_000),   # 1.200.000 // 15 hari
        (1_000_000, 0, date(2026, 3, 1), 1, 32_258),            # hari kiriman: 1.000.000 // 31
        (800_000, 900_000, date(2026, 6, 20), 5, -6_667),       # boros: -100.000 // 15, boleh negatif
        # kiriman besok: tinggal 1 hari
        (500_000, 450_000, date(2026, 12, 4), 5, 50_000),
        # Desember ke Januari: 20 Des -> 5 Jan = 16 hari
        (1_600_000, 0, date(2026, 12, 20), 5, 100_000),
        # payday 31 di Februari: 10 Feb -> 28 Feb = 18 hari
        (900_000, 0, date(2027, 2, 10), 31, 50_000),
    ],
)
def test_safe_to_spend(budget, spent, today, payday, harapan):
    hasil = safe_to_spend(budget, spent, today, payday)
    assert hasil == harapan
    assert isinstance(hasil, int)


# ---------- db.py ----------
@pytest.fixture(autouse=True)
def _db_sementara(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "uji.db"))


def test_settings_simpan_dan_ambil():
    assert db.get_settings(1) is None
    db.save_settings(1, 1_500_000, 5)
    assert db.get_settings(1) == (1_500_000, 5)
    db.save_settings(1, 2_000_000, 10)          # menimpa, bukan menambah
    assert db.get_settings(1) == (2_000_000, 10)


@pytest.mark.parametrize(("budget", "payday"), [(0, 5), (-1, 5), (1000, 0), (1000, 32)])
def test_settings_tidak_valid(budget, payday):
    with pytest.raises(ValueError):
        db.save_settings(1, budget, payday)
    assert db.get_settings(1) is None


def test_spent_between_rentang_dan_user():
    db.add_expense(1, 18_000, "nasi padang", "Makanan", date(2026, 12, 1))
    db.add_expense(1, 10_000, "parkir", None, date(2026, 12, 5))
    db.add_expense(1, 50_000, "bensin", "Transport", date(2026, 12, 6))   # di luar (end eksklusif)
    db.add_expense(2, 99_000, "milik user lain", None, date(2026, 12, 2))
    assert db.spent_between(1, date(2026, 12, 1), date(2026, 12, 6)) == 28_000
    assert db.spent_between(2, date(2026, 12, 1), date(2026, 12, 6)) == 99_000
    assert db.spent_between(3, date(2026, 12, 1), date(2026, 12, 6)) == 0
    assert db.spent_between(1, date(2026, 12, 5), date(2026, 12, 5)) == 0


def test_sql_injection_tidak_bocor():
    db.add_expense(1, 1_000, "x'); DROP TABLE expenses;--", None, date(2026, 12, 1))
    assert db.spent_between(1, date(2026, 12, 1), date(2026, 12, 2)) == 1_000


def test_expense_nominal_harus_int_positif():
    with pytest.raises(ValueError):
        db.add_expense(1, 0, "nol", None, date(2026, 12, 1))
    with pytest.raises(ValueError):
        db.add_expense(1, 1.5, "pecahan", None, date(2026, 12, 1))  # type: ignore[arg-type]