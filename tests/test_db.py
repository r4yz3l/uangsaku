from datetime import date

import pytest

from uangsaku import db


@pytest.fixture(autouse=True)
def db_sementara(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))


def test_list_user_ids_kosong():
    assert db.list_user_ids() == []


def test_list_user_ids_hanya_user_dengan_settings():
    db.save_settings(2, 1_000_000, 1)
    db.save_settings(1, 500_000, 15)
    db.add_expense(3, 10_000, "es teh", None, date(2026, 12, 9))  # tanpa settings
    assert db.list_user_ids() == [1, 2]


def test_has_expense_on():
    hari = date(2026, 12, 9)
    db.add_expense(1, 18_000, "nasi padang", "makan", hari)
    assert db.has_expense_on(1, hari) is True
    assert db.has_expense_on(1, date(2026, 12, 8)) is False  # hari lain
    assert db.has_expense_on(2, hari) is False  # user lain