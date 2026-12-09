from datetime import date

import pytest

from uangsaku import db
from uangsaku.bot.handlers import Status, hitung_status

HARI_INI = date(2026, 12, 10)


@pytest.fixture(autouse=True)
def _db_sementara(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "tes.db"))


def test_belum_atur_mengembalikan_none() -> None:
    assert hitung_status(1, HARI_INI) is None


def test_status_dasar() -> None:
    db.save_settings(1, 1_500_000, 25)
    db.add_expense(1, 300_000, "kos", None, date(2026, 12, 5))
    db.add_expense(1, 18_000, "nasi padang", "makan", HARI_INI)
    assert hitung_status(1, HARI_INI) == Status(
        batas=80_000,  # (1.500.000 - 300.000) // 15 hari
        terpakai_hari_ini=18_000,
        sisa=62_000,
        kiriman_berikutnya=date(2026, 12, 25),
    )


def test_sisa_boleh_negatif() -> None:
    db.save_settings(1, 1_500_000, 25)
    db.add_expense(1, 150_000, "tiket", None, HARI_INI)
    status = hitung_status(1, HARI_INI)
    assert status is not None
    assert status.sisa == 100_000 - 150_000


def test_data_user_lain_tidak_ikut() -> None:
    db.save_settings(1, 1_500_000, 25)
    db.save_settings(2, 1_500_000, 25)
    db.add_expense(2, 900_000, "milik user 2", None, date(2026, 12, 5))
    status = hitung_status(1, HARI_INI)
    assert status is not None
    assert status.batas == 100_000  # 1.500.000 // 15, tanpa pengeluaran user 2
