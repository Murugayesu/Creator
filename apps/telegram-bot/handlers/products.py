"""
Creator Telegram Bot — Product Management Handlers.

Create new products, list products, switch between products,
and handle all approval/rejection callback buttons.

All approval actions pass explicit `intent` to the agent server
so routing is deterministic (no keyword guessing).
"""

from __future__ import annotations

import os

import httpx
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

router = Router(name="products")

AGENT_SERVER_URL = os.getenv("AGENT_SERVER_URL", "http://localhost:8000")

# ─── FSM States ───────────────────────────────────────────────────


class NewProductStates(StatesGroup):
    """States for the new product creation flow."""
    waiting_for_idea = State()


class FeedbackStates(StatesGroup):
    """States for collecting specific feedback."""
    waiting_for_tweak = State()
    waiting_for_customize = State()
    waiting_for_revision = State()


# ─── /new Command ─────────────────────────────────────────────────


@router.message(Command("new"))
async def cmd_new(message: Message, state: FSMContext) -> None:
    """Handle /new — prompt user for a product idea."""
    await state.set_state(NewProductStates.waiting_for_idea)
    await message.answer(
        "💡 **New Product**\n\n"
        "Describe your SaaS idea. Be as detailed as you'd like — "
        "I'll ask clarifying questions if needed.\n\n"
        "_Example: An AI-powered resume screener for HR teams at small companies_"
    )


@router.callback_query(F.data == "new_product")
async def cb_new_product(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle inline button for new product."""
    await callback.answer()
    await state.set_state(NewProductStates.waiting_for_idea)
    await callback.message.answer(  # type: ignore[union-attr]
        "💡 **New Product**\n\n"
        "Describe your SaaS idea. Be as detailed as you'd like — "
        "I'll ask clarifying questions if needed.\n\n"
        "_Example: An AI-powered resume screener for HR teams at small companies_"
    )


@router.message(NewProductStates.waiting_for_idea)
async def handle_new_idea(message: Message, state: FSMContext) -> None:
    """Process the user's product idea — create product and start Commander."""
    await state.clear()
    idea = message.text or ""

    if len(idea.strip()) < 10:
        await message.answer("⚠️ Please describe your idea in more detail (at least a sentence).")
        return

    # Extract a short name from the idea
    name = idea[:60].strip().rstrip(".")
    thinking_msg = await message.answer("🧠 Processing your idea...")

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Create the product
            response = await client.post(
                f"{AGENT_SERVER_URL}/api/v1/products",
                json={"name": name, "description": idea},
            )
            response.raise_for_status()
            product = response.json()
            product_id = product["id"]

            # Store active product in FSM
            await state.update_data(active_product_id=product_id)

            # Send the idea to Commander Agent
            response = await client.post(
                f"{AGENT_SERVER_URL}/api/v1/chat/message",
                json={"content": idea, "product_id": product_id},
            )
            response.raise_for_status()
            result = response.json()

        await thinking_msg.delete()

        # Send Commander's response
        commander_response = result.get("response", "I'm processing your idea...")
        stage = result.get("stage", "intake")
        product_name = result.get("product_name", name)

        # Build contextual keyboard
        keyboard = _build_stage_keyboard(stage, product_id)

        await message.answer(
            f"📋 **{product_name}**\n\n{commander_response}",
            reply_markup=keyboard,
        )

    except httpx.ConnectError:
        await thinking_msg.delete()
        await message.answer(
            "❌ **Agent Server Offline**\n\n"
            "Start the agent server first:\n"
            "`docker compose up -d`\n"
            "`cd apps/agent-server && uvicorn app.main:app --reload`"
        )
    except Exception as e:
        await thinking_msg.delete()
        await message.answer(f"❌ Error: {e}")


# ─── /products Command ────────────────────────────────────────────


@router.message(Command("products"))
async def cmd_products(message: Message) -> None:
    """Handle /products — list all products."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{AGENT_SERVER_URL}/api/v1/products")
            response.raise_for_status()
            data = response.json()

        products = data.get("products", [])

        if not products:
            await message.answer(
                "📭 **No products yet.**\n\n"
                "Use /new or send me an idea to get started!"
            )
            return

        # Status emoji mapping
        status_emoji = {
            "idea": "💡", "validating": "🔍", "validated": "✅",
            "rejected": "❌", "designing": "🎨", "design_approved": "🎨✅",
            "planning": "🔧", "building": "🔨", "reviewing": "👀",
            "deploying": "🚀", "live": "🟢", "paused": "⏸️", "archived": "📦",
        }

        text = "📦 **Your Products**\n\n"
        buttons = []

        for p in products:
            emoji = status_emoji.get(p["status"], "❓")
            text += f"{emoji} **{p['name'][:40]}** — _{p['status']}_\n"
            buttons.append([
                InlineKeyboardButton(
                    text=f"{emoji} {p['name'][:30]}",
                    callback_data=f"sel:{p['id'][:32]}",
                )
            ])

        keyboard = InlineKeyboardMarkup(inline_keyboard=buttons) if buttons else None
        await message.answer(text, reply_markup=keyboard)

    except httpx.ConnectError:
        await message.answer("❌ Agent Server is offline. Run `docker compose up -d`.")
    except Exception as e:
        await message.answer(f"❌ Error: {e}")


@router.callback_query(F.data == "list_products")
async def cb_list_products(callback: CallbackQuery) -> None:
    """Handle inline button for listing products."""
    await callback.answer()
    await cmd_products(callback.message)  # type: ignore[arg-type]


# ─── Product Selection ────────────────────────────────────────────


@router.callback_query(F.data.startswith("sel:"))
async def cb_select_product(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle selecting a product from the list."""
    await callback.answer("Switched ✅")
    product_id = callback.data.split(":", 1)[1]  # type: ignore[union-attr]
    await state.update_data(active_product_id=product_id)
    await callback.message.answer(  # type: ignore[union-attr]
        "🔄 Switched to product. Send messages to continue working on it."
    )


# ─── Approval Callbacks (with explicit intents) ──────────────────


async def _send_decision(
    callback: CallbackQuery,
    product_id: str,
    message: str,
    intent: str,
) -> None:
    """Forward an approval decision to the Commander Agent with explicit intent."""
    await callback.answer(f"Processing...")

    thinking_msg = await callback.message.answer("🧠 Processing your decision...")  # type: ignore[union-attr]

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{AGENT_SERVER_URL}/api/v1/chat/message",
                json={
                    "content": message,
                    "product_id": product_id,
                    "intent": intent,
                },
            )
            response.raise_for_status()
            result = response.json()

        await thinking_msg.delete()

        commander_response = result.get("response", "Processing...")
        stage = result.get("stage", "")
        keyboard = _build_stage_keyboard(stage, product_id)

        # Send text response
        product_name = result.get("product_name", "")
        header = f"**{product_name}**\n\n" if product_name else ""
        await callback.message.answer(  # type: ignore[union-attr]
            f"{header}{commander_response}",
            reply_markup=keyboard,
        )

        # If mockups were generated, send them as photos
        mockup_urls = result.get("mockup_urls", [])
        for i, url in enumerate(mockup_urls):
            if url.startswith("http"):
                try:
                    await callback.message.answer_photo(  # type: ignore[union-attr]
                        photo=url,
                        caption=f"📐 Mockup {i + 1}",
                    )
                except Exception:
                    await callback.message.answer(  # type: ignore[union-attr]
                        f"📐 Mockup {i + 1}: {url}"
                    )

    except httpx.ConnectError:
        await thinking_msg.delete()
        await callback.message.answer("❌ Agent Server is offline.")  # type: ignore[union-attr]
    except Exception as e:
        await thinking_msg.delete()
        await callback.message.answer(f"❌ Error: {e}")  # type: ignore[union-attr]


@router.callback_query(F.data.startswith("approve:"))
async def cb_approve(callback: CallbackQuery) -> None:
    """Handle approval buttons (validation, design, plan)."""
    product_id = callback.data.split(":", 1)[1]  # type: ignore[union-attr]
    await _send_decision(callback, product_id, "Approved. Proceed.", "approve")


@router.callback_query(F.data.startswith("pivot:"))
async def cb_pivot(callback: CallbackQuery) -> None:
    """Handle pivot request after validation."""
    product_id = callback.data.split(":", 1)[1]  # type: ignore[union-attr]
    await _send_decision(callback, product_id, "I want to pivot this idea.", "revise")


@router.callback_query(F.data.startswith("skip:"))
async def cb_skip(callback: CallbackQuery) -> None:
    """Handle skip/reject after validation."""
    product_id = callback.data.split(":", 1)[1]  # type: ignore[union-attr]
    await _send_decision(callback, product_id, "Skip this idea.", "reject")


@router.callback_query(F.data.startswith("tweak:"))
async def cb_tweak(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle design tweak request — prompts user for specific feedback."""
    await callback.answer()
    product_id = callback.data.split(":", 1)[1]  # type: ignore[union-attr]
    await state.set_state(FeedbackStates.waiting_for_tweak)
    await state.update_data(active_product_id=product_id)
    await callback.message.answer(  # type: ignore[union-attr]
        "✏️ **Tweak Design**\n\n"
        "Describe what you'd like to change:\n"
        "• _Make the color scheme darker_\n"
        "• _Add a sidebar navigation_\n"
        "• _Use a more minimalist layout_"
    )


@router.message(FeedbackStates.waiting_for_tweak)
async def handle_tweak_feedback(message: Message, state: FSMContext) -> None:
    """Process design tweak feedback and send to agent."""
    data = await state.get_data()
    product_id = data.get("active_product_id", "")
    await state.clear()

    if not product_id:
        await message.answer("❌ No active product. Use /products to select one.")
        return

    feedback = message.text or ""
    thinking_msg = await message.answer("🎨 Revising design...")

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{AGENT_SERVER_URL}/api/v1/chat/message",
                json={
                    "content": feedback,
                    "product_id": product_id,
                    "intent": "revise",
                },
            )
            response.raise_for_status()
            result = response.json()

        await thinking_msg.delete()

        commander_response = result.get("response", "Design updated.")
        stage = result.get("stage", "design_review")
        keyboard = _build_stage_keyboard(stage, product_id)

        await message.answer(commander_response, reply_markup=keyboard)

        # Send mockup images if generated
        for i, url in enumerate(result.get("mockup_urls", [])):
            if url.startswith("http"):
                try:
                    await message.answer_photo(photo=url, caption=f"📐 Revised mockup {i + 1}")
                except Exception:
                    await message.answer(f"📐 Revised mockup {i + 1}: {url}")

    except Exception as e:
        await thinking_msg.delete()
        await message.answer(f"❌ Error: {e}")


@router.callback_query(F.data.startswith("redesign:"))
async def cb_redesign(callback: CallbackQuery) -> None:
    """Handle full redesign request."""
    product_id = callback.data.split(":", 1)[1]  # type: ignore[union-attr]
    await _send_decision(callback, product_id, "Start a completely fresh design.", "reject")


@router.callback_query(F.data.startswith("customize:"))
async def cb_customize(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle stack customization — prompts user for preferences."""
    await callback.answer()
    product_id = callback.data.split(":", 1)[1]  # type: ignore[union-attr]
    await state.set_state(FeedbackStates.waiting_for_customize)
    await state.update_data(active_product_id=product_id)
    await callback.message.answer(  # type: ignore[union-attr]
        "🔧 **Customize Stack**\n\n"
        "Tell me your preferences:\n"
        "• _Use Next.js for frontend_\n"
        "• _I want Supabase instead of custom backend_\n"
        "• _Deploy on Railway instead of Vercel_"
    )


@router.message(FeedbackStates.waiting_for_customize)
async def handle_customize_feedback(message: Message, state: FSMContext) -> None:
    """Process stack customization feedback."""
    data = await state.get_data()
    product_id = data.get("active_product_id", "")
    await state.clear()

    if not product_id:
        await message.answer("❌ No active product. Use /products to select one.")
        return

    feedback = message.text or ""
    thinking_msg = await message.answer("🔧 Updating stack...")

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{AGENT_SERVER_URL}/api/v1/chat/message",
                json={
                    "content": feedback,
                    "product_id": product_id,
                    "intent": "revise",
                },
            )
            response.raise_for_status()
            result = response.json()

        await thinking_msg.delete()
        stage = result.get("stage", "plan_review")
        keyboard = _build_stage_keyboard(stage, product_id)
        await message.answer(result.get("response", "Stack updated."), reply_markup=keyboard)

    except Exception as e:
        await thinking_msg.delete()
        await message.answer(f"❌ Error: {e}")


@router.callback_query(F.data.startswith("deploy:"))
async def cb_deploy(callback: CallbackQuery) -> None:
    """Handle deploy approval."""
    product_id = callback.data.split(":", 1)[1]  # type: ignore[union-attr]
    await _send_decision(callback, product_id, "Deploy to production.", "approve")


@router.callback_query(F.data.startswith("viewcode:"))
async def cb_viewcode(callback: CallbackQuery) -> None:
    """Handle view code request."""
    product_id = callback.data.split(":", 1)[1]  # type: ignore[union-attr]
    await _send_decision(callback, product_id, "Show me the generated code.", "chat")


@router.callback_query(F.data.startswith("revise:"))
async def cb_revise(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle revision request — prompts user for specifics."""
    await callback.answer()
    product_id = callback.data.split(":", 1)[1]  # type: ignore[union-attr]
    await state.set_state(FeedbackStates.waiting_for_revision)
    await state.update_data(active_product_id=product_id)
    await callback.message.answer(  # type: ignore[union-attr]
        "📝 **Revision Request**\n\n"
        "Be specific about what needs to change:\n"
        "• _The login page needs social auth buttons_\n"
        "• _Add rate limiting to the API_\n"
        "• _The dashboard layout should be grid-based_"
    )


@router.message(FeedbackStates.waiting_for_revision)
async def handle_revision_feedback(message: Message, state: FSMContext) -> None:
    """Process revision feedback."""
    data = await state.get_data()
    product_id = data.get("active_product_id", "")
    await state.clear()

    if not product_id:
        await message.answer("❌ No active product. Use /products to select one.")
        return

    feedback = message.text or ""
    thinking_msg = await message.answer("📝 Processing revision...")

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{AGENT_SERVER_URL}/api/v1/chat/message",
                json={
                    "content": feedback,
                    "product_id": product_id,
                    "intent": "revise",
                },
            )
            response.raise_for_status()
            result = response.json()

        await thinking_msg.delete()
        stage = result.get("stage", "")
        keyboard = _build_stage_keyboard(stage, product_id)
        await message.answer(result.get("response", "Revision processed."), reply_markup=keyboard)

    except Exception as e:
        await thinking_msg.delete()
        await message.answer(f"❌ Error: {e}")


# ─── Helpers ──────────────────────────────────────────────────────


def _build_stage_keyboard(stage: str, product_id: str) -> InlineKeyboardMarkup | None:
    """Build contextual inline keyboard based on the current pipeline stage."""
    # Truncate product_id for callback data (Telegram 64-byte limit)
    pid = product_id[:32]
    buttons: list[list[InlineKeyboardButton]] = []

    if stage in ("intake",):
        # After intake, offer to proceed to validation
        buttons = [
            [
                InlineKeyboardButton(text="🔍 Validate Idea", callback_data=f"approve:{pid}"),
            ]
        ]
    elif stage in ("validation_review",):
        buttons = [
            [
                InlineKeyboardButton(text="🔨 Build It!", callback_data=f"approve:{pid}"),
                InlineKeyboardButton(text="🔄 Pivot", callback_data=f"pivot:{pid}"),
                InlineKeyboardButton(text="❌ Skip", callback_data=f"skip:{pid}"),
            ]
        ]
    elif stage in ("design_review", "design_iterating"):
        buttons = [
            [
                InlineKeyboardButton(text="✅ Approve", callback_data=f"approve:{pid}"),
                InlineKeyboardButton(text="✏️ Tweak", callback_data=f"tweak:{pid}"),
                InlineKeyboardButton(text="🔄 Redo", callback_data=f"redesign:{pid}"),
            ]
        ]
    elif stage in ("plan_review",):
        buttons = [
            [
                InlineKeyboardButton(text="✅ Recommended", callback_data=f"approve:{pid}"),
                InlineKeyboardButton(text="🔧 Customize", callback_data=f"customize:{pid}"),
            ]
        ]
    elif stage in ("approval",):
        buttons = [
            [
                InlineKeyboardButton(text="✅ Deploy", callback_data=f"deploy:{pid}"),
                InlineKeyboardButton(text="📄 Code", callback_data=f"viewcode:{pid}"),
                InlineKeyboardButton(text="❌ Revise", callback_data=f"revise:{pid}"),
            ]
        ]

    return InlineKeyboardMarkup(inline_keyboard=buttons) if buttons else None
