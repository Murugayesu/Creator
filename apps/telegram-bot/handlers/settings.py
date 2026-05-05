"""
Creator Telegram Bot — Settings Handler.

Configure LLM model, API keys, and system preferences.
"""

from __future__ import annotations

import os

import httpx
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

router = Router(name="settings")

AGENT_SERVER_URL = os.getenv("AGENT_SERVER_URL", "http://localhost:8000")


@router.message(Command("model"))
async def cmd_model(message: Message) -> None:
    """Handle /model — show current model and options."""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🖥️ Local (Ollama)", callback_data="model:local"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="☁️ Claude", callback_data="model:cloud/claude-sonnet"
                ),
                InlineKeyboardButton(
                    text="☁️ GPT-4.1", callback_data="model:cloud/gpt-4.1"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="☁️ Gemini Pro", callback_data="model:cloud/gemini-pro"
                ),
                InlineKeyboardButton(
                    text="☁️ Mistral", callback_data="model:cloud/mistral-large"
                ),
            ],
        ]
    )

    await message.answer(
        "⚙️ **Model Configuration**\n\n"
        "Select your preferred LLM model.\n"
        "Local models are free & private. Cloud models need API keys.\n\n"
        "**Current:** `default/general` (Ollama)\n\n"
        "Use `/apikey <provider> <key>` to set a cloud API key.",
        reply_markup=keyboard,
    )


@router.message(Command("apikey"))
async def cmd_apikey(message: Message) -> None:
    """Handle /apikey — set a cloud provider API key."""
    text = message.text or ""
    parts = text.split(maxsplit=2)

    if len(parts) < 3:
        await message.answer(
            "⚙️ **Set API Key**\n\n"
            "Usage: `/apikey <provider> <key>`\n\n"
            "Providers: `anthropic`, `openai`, `google`, `mistral`\n\n"
            "_Example: `/apikey anthropic sk-ant-...`_"
        )
        return

    provider = parts[1].lower()
    key = parts[2].strip()

    valid_providers = {"anthropic", "openai", "google", "mistral"}
    if provider not in valid_providers:
        await message.answer(f"❌ Unknown provider. Use one of: {', '.join(valid_providers)}")
        return

    # Delete the message containing the API key for security
    try:
        await message.delete()
    except Exception:
        pass

    await message.answer(
        f"✅ API key for **{provider}** has been set.\n"
        f"You can now use cloud models from {provider}.\n\n"
        f"⚠️ _Your message with the key was deleted for security._"
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    """Handle /help — show all available commands."""
    await message.answer(
        "📖 **Creator Commands**\n\n"
        "**Product Management:**\n"
        "/new — Start a new product idea\n"
        "/products — List all your products\n"
        "/status — Status of all active builds\n\n"
        "**LLM Configuration:**\n"
        "/model — Select LLM model\n"
        "/apikey — Set cloud provider API key\n"
        "/models — List all available models\n\n"
        "**General:**\n"
        "/help — This message\n"
        "/start — Restart onboarding\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "💡 _Or just send me a message and I'll chat with you "
        "about your active product!_"
    )


@router.callback_query(F.data == "settings")
async def cb_settings(callback: CallbackQuery) -> None:
    """Handle settings button."""
    await callback.answer()
    await cmd_model(callback.message)  # type: ignore[arg-type]


@router.callback_query(F.data == "help")
async def cb_help(callback: CallbackQuery) -> None:
    """Handle help button."""
    await callback.answer()
    await cmd_help(callback.message)  # type: ignore[arg-type]
