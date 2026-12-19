"""Pengingat harian: kirim pesan ke user yang hari ini belum mencatat pengeluaran."""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable
from datetime import date, time

from telegram.error import TelegramError
from telegram.ext import Application, ContextTypes

from uangsaku import db
from uangsaku.bot.handlers import hitung_status
from uangsaku.bot.helpers import ZONA, format_rupiah, today_jakarta

logger = logging.getLogger(__name__)

DEFAULT_WAKTU = "19:00"


def parse_reminder_time(value: str | None) -> time:
    """'19:00' -> time(19, 0, tzinfo=Asia/Jakarta). Kosong/None -> default 19:00."""
    teks = (value or "").strip() or DEFAULT_WAKTU
    try:
        jam, menit = teks.split(":")
        return time(int(jam), int(menit), tzinfo=ZONA)
    except ValueError:
        raise ValueError(
            f"REMINDER_TIME tidak valid: {teks!r} (pakai format HH:MM, mis. 19:00)"
        ) from None


def _sudah_catat(user_id: int, day: date) -> bool:
    return db.has_expense_on(user_id, day)


def users_to_remind(
    user_ids: Iterable[int], day: date, sudah_catat: Callable[[int, date], bool]
) -> list[int]:
    return [uid for uid in user_ids if not sudah_catat(uid, day)]


def pesan_pengingat(batas: int | None) -> str:
    teks = "Hai! Hari ini kamu belum catat pengeluaran."
    if batas is not None:
        teks += f" Batas hari ini: {format_rupiah(batas)}."
    return f"{teks}\nKirim aja pengeluaranmu, misal: nasi padang 18k"


async def kirim_pengingat(context: ContextTypes.DEFAULT_TYPE) -> None:
    today = today_jakarta()
    semua = db.list_user_ids()
    target = users_to_remind(semua, today, _sudah_catat)
    logger.info(
        "Pengingat: %d dikirim, %d dilewati (sudah catat)",
        len(target),
        len(semua) - len(target),
    )
    # Chat private: chat_id sama dengan user_id.
    for user_id in target:
        status = hitung_status(user_id, today)
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=pesan_pengingat(status.batas if status else None),
            )
        except TelegramError as err:
            # Mis. user memblokir bot. Jangan hentikan pengingat untuk user lain.
            logger.warning("Gagal kirim pengingat ke user %s: %s", user_id, err)


def register_reminders(app: Application, waktu: time) -> None:
    if app.job_queue is None:
        raise RuntimeError("JobQueue tidak ada: pasang python-telegram-bot[job-queue].")
    app.job_queue.run_daily(kirim_pengingat, waktu, name="pengingat-harian")
