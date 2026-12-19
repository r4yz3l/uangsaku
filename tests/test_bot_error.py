import asyncio
import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock

from telegram.error import TelegramError
from telegram.ext import Application

from uangsaku.bot import handlers


def _jalankan(update: object, error: Exception) -> None:
    context = SimpleNamespace(error=error)
    asyncio.run(handlers.on_error(update, context))


def test_error_dibalas_ke_user() -> None:
    reply = AsyncMock()
    update = SimpleNamespace(effective_message=SimpleNamespace(reply_text=reply))
    _jalankan(update, RuntimeError("boom"))
    reply.assert_awaited_once()
    assert "error" in reply.await_args.args[0].lower()


def test_error_tanpa_update_tidak_crash() -> None:
    # Mis. error dari polling: tidak ada pesan user untuk dibalas.
    _jalankan(None, RuntimeError("boom"))


def test_gagal_membalas_tidak_melempar_error() -> None:
    reply = AsyncMock(side_effect=TelegramError("diblokir"))
    update = SimpleNamespace(effective_message=SimpleNamespace(reply_text=reply))
    _jalankan(update, RuntimeError("boom"))
    reply.assert_awaited_once()


def test_traceback_dicatat_di_log(caplog) -> None:
    update = SimpleNamespace(effective_message=SimpleNamespace(reply_text=AsyncMock()))
    err = RuntimeError("boom")
    with caplog.at_level(logging.ERROR):
        _jalankan(update, err)
    assert any(r.exc_info and r.exc_info[1] is err for r in caplog.records)


def test_error_handler_terdaftar() -> None:
    app = Application.builder().token("123456:TEST").build()
    handlers.register_handlers(app)
    assert handlers.on_error in app.error_handlers