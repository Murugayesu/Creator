"""
Creator Telegram Bot — Chat Handler.

Handles free-form chat messages that are forwarded to the Commander Agent.
"""

from __future__ import annotations

import os

import httpx
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

router = Router(name="chat")

AGENT_SERVER_URL = os.getenv("AGENT_SERVER_URL", "http://localhost:8000")


@router.message(F.text & ~F.text.startswith("/"))
async def handle_chat_message(message: Message, state: FSMContext) -> None:
    """
    Handle any text message that isn't a command.
    Forwards to the Commander Agent for the active product.
    """
    text = message.text or ""

    if not text.strip():
        return

    # Get active product from FSM state
    data = await state.get_data()
    product_id = data.get("active_product_id")

    if not product_id:
        # No active product — treat as a new idea
        await message.answer(
            "💡 You don't have an active product.\n\n"
            "Use /new to start a new product, or /products to select an existing one."
        )
        return

    thinking_msg = await message.answer("🧠 Thinking...")

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{AGENT_SERVER_URL}/api/v1/chat/message",
                json={"content": text, "product_id": product_id},
            )
            response.raise_for_status()
            result = response.json()

        await thinking_msg.delete()

        commander_response = result.get("response", "...")
        if commander_response:
            # Telegram has a 4096 char limit — split if needed
            for chunk in _split_message(commander_response):
                await message.answer(chunk)

    except httpx.ConnectError:
        await thinking_msg.delete()
        await message.answer("❌ Agent Server is offline.")
    except Exception as e:
        await thinking_msg.delete()
        await message.answer(f"❌ Error: {e}")


def _split_message(text: str, max_len: int = 4000) -> list[str]:
    """Split a long message into Telegram-safe chunks."""
    if len(text) <= max_len:
        return [text]

    chunks = []
    while text:
        if len(text) <= max_len:
            chunks.append(text)
            break

        # Try to split at a newline
        split_pos = text.rfind("\n", 0, max_len)
        if split_pos == -1:
            split_pos = max_len

        chunks.append(text[:split_pos])
        text = text[split_pos:].lstrip("\n")

    return chunks
