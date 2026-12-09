"""Handler Telegram. Hanya chat private; semua data diakses lewat user_id pengirim."""

from __future__ import annotations

from telegram import Update
from telegram.ext import (
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from uangsaku import db
from uangsaku.bot.helpers import format_rupiah, parse_positive_int

ASK_BUDGET, ASK_PAYDAY = range(2)

PRIVATE = filters.ChatType.PRIVATE
TEXT_ONLY = filters.TEXT & ~filters.COMMAND & PRIVATE


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.message is None:
        return ConversationHandler.END
    context.user_data.clear()
    await update.message.reply_text(
        "Halo! Aku UangSaku 👋 Aku bantu catat uang sakumu.\n\n"
        "Pertama, berapa uang bulananmu? Contoh: 1500000\n"
        "(ketik /batal kalau mau keluar)"
    )
    return ASK_BUDGET


async def receive_budget(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.message is None or update.message.text is None:
        return ConversationHandler.END
    budget = parse_positive_int(update.message.text)
    if budget is None:
        await update.message.reply_text(
            "Hmm, itu bukan nominal yang valid. Ketik angka saja ya, "
            "misal 1500000 (harus lebih dari 0)."
        )
        return ASK_BUDGET
    context.user_data["budget"] = budget
    await update.message.reply_text(
        f"Oke, {format_rupiah(budget)} per bulan.\n\n"
        "Tanggal berapa biasanya uang kiriman datang? (1-31)"
    )
    return ASK_PAYDAY


async def receive_payday(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.message is None or update.message.text is None:
        return ConversationHandler.END
    payday = parse_positive_int(update.message.text)
    if payday is None or not 1 <= payday <= 31:
        await update.message.reply_text(
            "Tanggal harus angka 1 sampai 31. Coba lagi ya, misal 5."
        )
        return ASK_PAYDAY

    user = update.effective_user
    budget = context.user_data.get("budget")
    if user is None or budget is None:  # state hilang (mis. bot restart)
        await update.message.reply_text("Sesi habis, ketik /start untuk mulai lagi.")
        return ConversationHandler.END

    db.save_settings(user.id, budget, payday)
    context.user_data.clear()
    await update.message.reply_text(
        f"Beres! Uang bulanan {format_rupiah(budget)}, kiriman tiap tanggal {payday}.\n\n"
        "Sekarang tinggal kirim pengeluaranmu, contoh: nasi padang 18k"
    )
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    if update.message:
        await update.message.reply_text(
            "Dibatalkan. Ketik /start kalau mau mulai lagi."
        )
    return ConversationHandler.END


def build_start_conversation() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[CommandHandler("start", start, filters=PRIVATE)],
        states={
            ASK_BUDGET: [MessageHandler(TEXT_ONLY, receive_budget)],
            ASK_PAYDAY: [MessageHandler(TEXT_ONLY, receive_payday)],
        },
        fallbacks=[CommandHandler("batal", cancel, filters=PRIVATE)],
    )
