from datetime import date

import pytest

from uangsaku import db
from uangsaku.bot import handlers


@pytest.fixture(autouse=True)
def lingkungan_tes(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setattr(handlers, "today_jakarta", lambda: date(2026, 12, 19))


def test_catat_aman():
    db.save_settings(1, 1_000_000, 30)
    teks = handlers._catat(1, 18_000, "nasi padang", None)
    assert "Batas hari ini: Rp90.909" in teks
    assert "Sisa: Rp72.909" in teks
    assert "lewat batas" not in teks


def test_catat_lewat_batas():
    db.save_settings(1, 100_000, 30)
    teks = handlers._catat(1, 18_000, "nasi padang", None)
    assert "lewat batas Rp8.910" in teks
    assert "dihitung ulang" in teks


def test_catat_jatah_habis():
    db.save_settings(1, 1, 30)
    teks = handlers._catat(1, 18_000, "nasi padang", None)
    assert "habis" in teks
    assert "dihitung ulang" not in teks