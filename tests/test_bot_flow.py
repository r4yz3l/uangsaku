import asyncio
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from uangsaku import db
from uangsaku.bot import handlers
from uangsaku.bot.helpers import BANTUAN, BELUM_ATUR

HARI_INI = date(2026, 12, 19)
BESOK = date(2026, 12, 20)


@pytest.fixture(autouse=True)
def lingkungan_tes(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "tes.db"))
    monkeypatch.setattr(handlers, "today_jakarta", lambda: HARI_INI)


def _pesan(text: str, user_id: int = 1) -> tuple[SimpleNamespace, AsyncMock]:
    reply = AsyncMock(return_value=SimpleNamespace(message_id=42))
    update = SimpleNamespace(
        message=SimpleNamespace(text=text, reply_text=reply),
        effective_user=SimpleNamespace(id=user_id),
    )
    return update, reply


def _klik(
    data: str, message_id: int = 42, user_id: int = 1
) -> tuple[SimpleNamespace, AsyncMock]:
    edit = AsyncMock()
    query = SimpleNamespace(
        data=data,
        answer=AsyncMock(),
        edit_message_text=edit,
        message=SimpleNamespace(message_id=message_id),
    )
    update = SimpleNamespace(
        callback_query=query, effective_user=SimpleNamespace(id=user_id)
    )
    return update, edit


def _konteks(pending: dict | None = None) -> SimpleNamespace:
    data: dict = {}
    if pending is not None:
        data["pending"] = pending
    return SimpleNamespace(user_data=data)


def _terpakai_hari_ini(user_id: int = 1) -> int:
    return db.spent_between(user_id, HARI_INI, BESOK)


def _pending() -> dict:
    return {
        "amount": 10_000,
        "description": "es teh 2 gelas",
        "category": "lainnya",
        "message_id": 42,
    }


# --- handle_text ---------------------------------------------------------------


def test_handle_text_belum_atur_budget() -> None:
    update, reply = _pesan("nasi padang 18k")
    asyncio.run(handlers.handle_text(update, _konteks()))
    reply.assert_awaited_once_with(BELUM_ATUR)


def test_handle_text_tanpa_nominal_balas_bantuan() -> None:
    db.save_settings(1, 1_000_000, 30)
    update, reply = _pesan("halo bot")
    asyncio.run(handlers.handle_text(update, _konteks()))
    reply.assert_awaited_once_with(BANTUAN)
    assert _terpakai_hari_ini() == 0


def test_handle_text_yakin_langsung_tercatat() -> None:
    db.save_settings(1, 1_000_000, 30)
    update, reply = _pesan("nasi padang 18k")
    asyncio.run(handlers.handle_text(update, _konteks()))
    assert "Tercatat" in reply.await_args.args[0]
    assert _terpakai_hari_ini() == 18_000


def test_handle_text_ragu_minta_konfirmasi_tanpa_menyimpan() -> None:
    db.save_settings(1, 1_000_000, 30)
    update, reply = _pesan("es teh 2 gelas 10k")
    context = _konteks()
    asyncio.run(handlers.handle_text(update, context))
    assert "reply_markup" in reply.await_args.kwargs
    assert context.user_data["pending"]["amount"] == 10_000
    assert context.user_data["pending"]["message_id"] == 42
    assert _terpakai_hari_ini() == 0


# --- on_confirm ----------------------------------------------------------------


def test_confirm_ya_menyimpan() -> None:
    db.save_settings(1, 1_000_000, 30)
    update, edit = _klik("confirm:yes")
    context = _konteks(_pending())
    asyncio.run(handlers.on_confirm(update, context))
    assert "Tercatat" in edit.await_args.args[0]
    assert _terpakai_hari_ini() == 10_000
    assert "pending" not in context.user_data


def test_confirm_ubah_tidak_menyimpan() -> None:
    db.save_settings(1, 1_000_000, 30)
    update, edit = _klik("confirm:edit")
    context = _konteks(_pending())
    asyncio.run(handlers.on_confirm(update, context))
    assert "ketik ulang" in edit.await_args.args[0]
    assert _terpakai_hari_ini() == 0
    assert "pending" not in context.user_data


def test_confirm_tombol_lama_ditolak() -> None:
    db.save_settings(1, 1_000_000, 30)
    update, edit = _klik("confirm:yes", message_id=99)  # beda dari message_id pending
    asyncio.run(handlers.on_confirm(update, _konteks(_pending())))
    assert "kedaluwarsa" in edit.await_args.args[0]
    assert _terpakai_hari_ini() == 0


def test_confirm_tanpa_pending_ditolak() -> None:
    db.save_settings(1, 1_000_000, 30)
    update, edit = _klik("confirm:yes")
    asyncio.run(handlers.on_confirm(update, _konteks()))
    assert "kedaluwarsa" in edit.await_args.args[0]
    assert _terpakai_hari_ini() == 0


# --- receive_budget (batas minimal) --------------------------------------------


def test_budget_di_bawah_minimal_ditolak() -> None:
    update, reply = _pesan(str(handlers.MIN_BUDGET - 1))
    context = _konteks()
    hasil = asyncio.run(handlers.receive_budget(update, context))
    assert hasil == handlers.ASK_BUDGET
    assert "minimal" in reply.await_args.args[0]
    assert "budget" not in context.user_data


def test_budget_tepat_minimal_diterima() -> None:
    update, _reply = _pesan(str(handlers.MIN_BUDGET))
    context = _konteks()
    hasil = asyncio.run(handlers.receive_budget(update, context))
    assert hasil == handlers.ASK_PAYDAY
    assert context.user_data["budget"] == handlers.MIN_BUDGET


def test_budget_bukan_angka_ditolak() -> None:
    update, reply = _pesan("banyak")
    context = _konteks()
    hasil = asyncio.run(handlers.receive_budget(update, context))
    assert hasil == handlers.ASK_BUDGET
    assert "bukan nominal" in reply.await_args.args[0]