from __future__ import annotations

import logging
import os

from dotenv import load_dotenv
from telegram.ext import Application

from uangsaku.bot.handlers import register_handlers
from uangsaku.bot.reminders import parse_reminder_time, register_reminders


def main() -> None:
    load_dotenv()
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise SystemExit("BOT_TOKEN belum diisi di .env")
    try:
        waktu = parse_reminder_time(os.getenv("REMINDER_TIME"))
    except ValueError as err:
        raise SystemExit(str(err)) from err

    logging.basicConfig(
        format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO
    )
    # httpx mencatat URL request di level INFO, dan URL itu memuat token bot.
    logging.getLogger("httpx").setLevel(logging.WARNING)

    app = Application.builder().token(token).build()
    register_handlers(app)
    register_reminders(app, waktu)
    app.run_polling()


if __name__ == "__main__":
    main()
