"""
Creator — Telegram Bot.

The primary interface for the Creator SaaS Factory.
Chat with your personal AI SaaS company via Telegram.
"""

from __future__ import annotations

import asyncio
import os
import sys

# Ensure UTF-8 output on Windows terminals
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from dotenv import load_dotenv

from handlers import chat, products, settings, start

load_dotenv()


def create_bot() -> tuple[Bot, Dispatcher]:
    """Create and configure the Telegram bot and dispatcher."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        print("❌ TELEGRAM_BOT_TOKEN not set in .env")
        sys.exit(1)

    bot = Bot(
        token=token,
        default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN),
    )
    dp = Dispatcher()

    # Register handlers
    dp.include_router(start.router)
    dp.include_router(products.router)
    dp.include_router(chat.router)
    dp.include_router(settings.router)

    return bot, dp


async def main() -> None:
    """Entry point — start the bot."""
    bot, dp = create_bot()

    print("[*] Creator Bot is starting...")
    print("    Send /start in Telegram to begin.")

    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
