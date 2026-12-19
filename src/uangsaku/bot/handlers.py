"""Handler Telegram. Hanya chat private; semua data diakses lewat user_id pengirim."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, timedelta

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from uangsaku import db
from uangsaku.bot.helpers import (
    BANTUAN,
    BELUM_ATUR,
    CONTOH,
    catatan_lewat_batas,
    format_rupiah,
    format_tercatat,
    parse_positive_int,
    today_jakarta,
)
from uangsaku.core.budget import cycle_start, next_payday, safe_to_spend
from uangsaku.core.parser import parse_expense

ASK_BUDGET, ASK_PAYDAY = range(2)
MIN_BUDGET = 100_000  # batas minimal uang bulanan

PRIVATE = filters.ChatType.PRIVATE
TEXT_ONLY = filters.TEXT & ~filters.COMMAND & PRIVATE
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Status:
    batas: int  # jatah belanja hari ini (rumus safe_to_spend)
    terpakai_hari_ini: int
    sisa: int  # batas - terpakai_hari_ini; boleh negatif
    kiriman_berikutnya: date


def hitung_status(user_id: int, today: date) -> Status | None:
    """None kalau user belum atur uang bulanan."""
    settings = db.get_settings(user_id)
    if settings is None:
        return None
    budget, payday = settings
    spent_before = db.spent_between(user_id, cycle_start(today, payday), today)
    batas = safe_to_spend(budget, spent_before, today, payday)
    terpakai = db.spent_between(user_id, today, today + timedelta(days=1))
    return Status(batas, terpakai, batas - terpakai, next_payday(today, payday))


def _catat(user_id: int, amount: int, desc: str, category: str | None) -> str:
    """Simpan pengeluaran hari ini, kembalikan teks balasan."""
    today = today_jakarta()
    desc = desc.strip() or "pengeluaran"
    db.add_expense(user_id, amount, desc, category, today)
    status = hitung_status(user_id, today)
    if status is None:  # seharusnya tidak terjadi: sudah dicek sebelum catat
        return f"Tercatat: {desc} {format_rupiah(amount)}"
    teks = format_tercatat(desc, amount, status.batas, status.sisa)
    catatan = catatan_lewat_batas(status.batas, status.sisa)
    return f"{teks}\n{catatan}" if catatan else teks


# --- /start: onboarding -----------------------------------------------------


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
    if budget < MIN_BUDGET:
        await update.message.reply_text(
            f"Uang bulanan minimal {format_rupiah(MIN_BUDGET)} ya. "
            "Coba lagi, misal 1500000."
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
        f"Sekarang tinggal kirim pengeluaranmu. {CONTOH}"
    )
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    if update.message:
        await update.message.reply_text(
            "Dibatalkan. Ketik /start kalau mau mulai lagi."
        )
    return ConversationHandler.END

async def batal_tanpa_proses(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message is not None:
        await update.message.reply_text(
            "Nggak ada proses yang lagi jalan. Ketik /bantuan buat lihat perintah."
        )

def build_start_conversation() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[CommandHandler("start", start, filters=PRIVATE)],
        states={
            ASK_BUDGET: [MessageHandler(TEXT_ONLY, receive_budget)],
            ASK_PAYDAY: [MessageHandler(TEXT_ONLY, receive_payday)],
        },
        fallbacks=[CommandHandler("batal", cancel, filters=PRIVATE)],
        allow_reentry=True,  # /start di tengah alur = mulai ulang
    )


# --- /sisa dan /bantuan -----------------------------------------------------


async def sisa(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if update.message is None or user is None:
        return
    status = hitung_status(user.id, today_jakarta())
    if status is None:
        await update.message.reply_text(BELUM_ATUR)
        return
    teks = (
        f"Batas hari ini: {format_rupiah(status.batas)}\n"
        f"Sudah terpakai: {format_rupiah(status.terpakai_hari_ini)}\n"
        f"Sisa hari ini: {format_rupiah(status.sisa)}\n"
        f"Kiriman berikutnya: {status.kiriman_berikutnya:%d/%m/%Y}"
    )
    catatan = catatan_lewat_batas(status.batas, status.sisa)
    if catatan:
        teks += f"\n\n{catatan}"
    await update.message.reply_text(teks)


async def bantuan(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message is not None:
        await update.message.reply_text(BANTUAN)


# --- catat pengeluaran (teks bebas) ------------------------------------------


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    msg = update.message
    if msg is None or msg.text is None or user is None:
        return
    if db.get_settings(user.id) is None:
        await msg.reply_text(BELUM_ATUR)
        return

    result = parse_expense(msg.text)
    if result.amount is None:
        await msg.reply_text(BANTUAN)
        return
    if result.confident:
        await msg.reply_text(
            _catat(user.id, result.amount, result.description, result.category)
        )
        return

    # Parser ragu: simpan sementara, minta konfirmasi.
    context.user_data["pending"] = {
        "amount": result.amount,
        "description": result.description,
        "category": result.category,
    }
    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Ya", callback_data="confirm:yes"),
                InlineKeyboardButton("Ubah", callback_data="confirm:edit"),
            ]
        ]
    )
    label = result.description.strip() or "pengeluaran"
    sent = await msg.reply_text(
        f"Maksudnya: {label} {format_rupiah(result.amount)}?", reply_markup=keyboard
    )
    context.user_data["pending"]["message_id"] = sent.message_id


async def on_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    user = update.effective_user
    if query is None or user is None:
        return
    await query.answer()

    pending = context.user_data.get("pending")
    # Tombol dari pesan lama (atau bot sempat restart) tidak boleh menyimpan data.
    if (
        pending is None
        or query.message is None
        or pending["message_id"] != query.message.message_id
    ):
        await query.edit_message_text(
            "Tombol ini sudah kedaluwarsa. Kirim ulang pengeluaranmu ya."
        )
        return
    context.user_data.pop("pending")

    if query.data == "confirm:yes":
        await query.edit_message_text(
            _catat(
                user.id, pending["amount"], pending["description"], pending["category"]
            )
        )
    else:
        await query.edit_message_text(f"Oke, ketik ulang pengeluaranmu. {CONTOH}")

async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Tangkap semua error handler: catat traceback, beri tahu user dengan ramah."""
    logger.error("Error saat memproses update", exc_info=context.error)
    message = getattr(update, "effective_message", None)
    if message is None:
        return
    try:
        await message.reply_text("Ups, ada error, coba lagi ya.")
    except TelegramError:
        logger.warning("Gagal mengirim pesan error ke user", exc_info=True)

def register_handlers(app: Application) -> None:
    """Urutan penting: conversation /start dulu, handler teks bebas paling akhir."""
    app.add_handler(build_start_conversation())
    app.add_handler(CommandHandler("batal", batal_tanpa_proses, filters=PRIVATE))
    app.add_handler(CommandHandler("sisa", sisa, filters=PRIVATE))
    app.add_handler(CommandHandler("bantuan", bantuan, filters=PRIVATE))
    app.add_handler(CallbackQueryHandler(on_confirm, pattern=r"^confirm:(yes|edit)$"))
    app.add_handler(MessageHandler(TEXT_ONLY, handle_text))
    app.add_error_handler(on_error)
