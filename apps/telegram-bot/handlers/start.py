"""
Creator Telegram Bot — /start Handler.

Professional onboarding experience when a user starts the bot.
"""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

router = Router(name="start")

WELCOME_MESSAGE = """\
🏭 **Welcome to Creator**

Your personal AI SaaS factory. Tell me your product ideas and I'll:

🔍 **Validate** — Market research & feasibility analysis
🎨 **Design** — UI mockups for your approval before coding
🔧 **Plan** — Present tech stack options for you to choose
🔨 **Build** — Generate production-grade code
✅ **Review** — You approve every change
🚀 **Deploy** — Ship to production automatically

*Everything runs on your machine. Your ideas stay private.*

━━━━━━━━━━━━━━━━━━━━━━

**Quick Start:**
• Send me a product idea in plain text
• Or use the buttons below

**Commands:**
/new — Start a new product
/products — View all your products
/model — Configure LLM model
/help — Full command list
"""


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    """Handle /start — onboard the user with a professional welcome."""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="💡 New Product Idea",
                    callback_data="new_product",
                ),
                InlineKeyboardButton(
                    text="📦 My Products",
                    callback_data="list_products",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="⚙️ Settings",
                    callback_data="settings",
                ),
                InlineKeyboardButton(
                    text="❓ Help",
                    callback_data="help",
                ),
            ],
        ]
    )

    await message.answer(WELCOME_MESSAGE, reply_markup=keyboard)
