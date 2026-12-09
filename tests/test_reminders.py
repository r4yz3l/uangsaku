import asyncio
from datetime import date, time
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from telegram.error import TelegramError

from uangsaku import db
from uangsaku.bot import reminders
from uangsaku.bot.helpers import ZONA

HARI_INI = date(2026, 12, 10)


@pytest.fixture(autouse=True)
def _db_sementara(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "tes.db"))
    monkeypatch.setattr(reminders, "today_jakarta", lambda: HARI_INI)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, time(19, 0, tzinfo=ZONA)),
        ("", time(19, 0, tzinfo=ZONA)),
        ("07:30", time(7, 30, tzinfo=ZONA)),
        (" 21:05 ", time(21, 5, tzinfo=ZONA)),
    ],
)
def test_parse_reminder_time(value: str | None, expected: time) -> None:
    assert reminders.parse_reminder_time(value) == expected


@pytest.mark.parametrize("value", ["25:00", "19:60", "abc", "19", "19:00:00"])
def test_parse_reminder_time_tidak_valid(value: str) -> None:
    with pytest.raises(ValueError, match="REMINDER_TIME"):
        reminders.parse_reminder_time(value)


def test_users_to_remind_hanya_yang_belum_catat() -> None:
    sudah = {2}
    hasil = reminders.users_to_remind(
        [1, 2, 3], HARI_INI, lambda uid, _day: uid in sudah
    )
    assert hasil == [1, 3]


def test_pesan_pengingat() -> None:
    assert "Rp93.750" in reminders.pesan_pengingat(93_750)
    assert "Batas" not in reminders.pesan_pengingat(None)


def _siapkan_tiga_user() -> None:
    for uid in (1, 2, 3):
        db.save_settings(uid, 1_500_000, 25)
    db.add_expense(2, 18_000, "nasi padang", "makan", HARI_INI)  # sudah catat
    db.add_expense(3, 18_000, "kemarin", None, date(2026, 12, 9))  # bukan hari ini


def _context(send: AsyncMock) -> SimpleNamespace:
    return SimpleNamespace(bot=SimpleNamespace(send_message=send))


def test_kirim_pengingat_hanya_ke_yang_belum_catat(monkeypatch) -> None:
    # list_user_ids milik Anggota 3; raising=False selama belum ada di db.py
    monkeypatch.setattr(db, "list_user_ids", lambda: [1, 2, 3], raising=False)
    _siapkan_tiga_user()
    send = AsyncMock()
    asyncio.run(reminders.kirim_pengingat(_context(send)))
    assert [c.kwargs["chat_id"] for c in send.await_args_list] == [1, 3]


def test_satu_gagal_tidak_menghentikan_yang_lain(monkeypatch) -> None:
    monkeypatch.setattr(db, "list_user_ids", lambda: [1, 3], raising=False)
    _siapkan_tiga_user()
    send = AsyncMock(side_effect=[TelegramError("diblokir"), None])
    asyncio.run(reminders.kirim_pengingat(_context(send)))
    assert send.await_count == 2
