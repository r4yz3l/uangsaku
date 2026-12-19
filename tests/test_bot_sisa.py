import asyncio
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from uangsaku import db
from uangsaku.bot import handlers
from uangsaku.bot.helpers import BELUM_ATUR

HARI_INI = date(2026, 12, 19)


@pytest.fixture(autouse=True)
def lingkungan_tes(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setattr(handlers, "today_jakarta", lambda: HARI_INI)


def _jalankan_sisa(user_id: int) -> str:
    reply = AsyncMock()
    update = SimpleNamespace(
        effective_user=SimpleNamespace(id=user_id),
        message=SimpleNamespace(reply_text=reply),
    )
    asyncio.run(handlers.sisa(update, None))
    return reply.await_args.args[0]


def test_sisa_belum_atur() -> None:
    assert _jalankan_sisa(1) == BELUM_ATUR


def test_sisa_aman() -> None:
    db.save_settings(1, 1_000_000, 30)  # 1.000.000 // 11 hari = 90.909
    teks = _jalankan_sisa(1)
    assert "Batas hari ini: Rp90.909" in teks
    assert "Sisa hari ini: Rp90.909" in teks
    assert "Kiriman berikutnya: 30/12/2026" in teks
    assert "lewat batas" not in teks


def test_sisa_lewat_batas() -> None:
    db.save_settings(1, 1_000_000, 30)
    db.add_expense(1, 100_000, "tiket", None, HARI_INI)
    teks = _jalankan_sisa(1)
    assert "Sisa hari ini: -Rp9.091" in teks
    assert "lewat batas Rp9.091" in teks