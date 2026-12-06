"""NexBot — Inline callback dispatcher.

Callback data format:
  nex:<action>:<platform>   → nex:open:myntra, nex:checkall:global, …

No API key, no buying, no third-party service — every action is open to
everyone. Old `myntra_*` buttons from in-flight messages just reopen the
home menu.
"""
from __future__ import annotations

import logging

from telebot.async_telebot import AsyncTeleBot
from telebot.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from core import user_store
from utils.formatting import sc, build_stats_msg

logger = logging.getLogger(__name__)


async def safe_edit(bot, chat_id: int, msg_id: int, text: str, markup=None) -> None:
    """Edit a message, ignoring 'message is not modified' / deleted errors."""
    try:
        await bot.edit_message_text(
            chat_id=chat_id, message_id=msg_id,
            text=text, reply_markup=markup, parse_mode="HTML",
        )
    except Exception:
        pass


class CallbackHandler:
    """Routes inline keyboard callbacks to the StartHandler."""

    def __init__(self, bot: AsyncTeleBot, start_hdlr=None) -> None:
        self.bot = bot
        self.start_hdlr = start_hdlr  # set after construction to avoid circular import

    async def dispatch(self, call: CallbackQuery) -> None:
        data = call.data or ""
        if data.startswith("nex:"):
            await self._dispatch_nex(call, data)
            return
        # Legacy myntra_* buttons from in-flight messages — reopen the home menu
        await self._handle_menu(call)

    async def _dispatch_nex(self, call: CallbackQuery, data: str) -> None:
        """Handle nex:<action>:<platform> callbacks."""
        parts = data.split(":", 3)
        if len(parts) < 3:
            await self.bot.answer_callback_query(call.id, "⚠️ Malformed callback")
            return
        action = parts[1]
        pkey = parts[2]

        if action == "open":
            # One platform → ask for a number, check it directly (no key, no buying)
            await self.start_hdlr.show_direct_check_prompt(
                pkey, call.from_user.id, call.message.chat.id, call.message.message_id,
            )
            await self.bot.answer_callback_query(call.id)

        elif action == "checkall":
            await self.start_hdlr.show_checkall_prompt(
                call.from_user.id, call.message.chat.id, call.message.message_id,
            )
            await self.bot.answer_callback_query(call.id)

        elif action == "checkall_cancel":
            await self.start_hdlr.cancel_checkall(
                call.from_user.id, call.message.chat.id, call.message.message_id,
            )
            await self.bot.answer_callback_query(call.id)

        elif action == "direct_cancel":
            await self.start_hdlr.cancel_direct_check(
                call.from_user.id, call.message.chat.id, call.message.message_id,
            )
            await self.bot.answer_callback_query(call.id)

        elif action == "stats_card":
            await self._handle_stats_card(call)

        elif action == "menu":
            await self._handle_menu(call)

        else:
            await self.bot.answer_callback_query(call.id, "⚠️ Unknown Action")

    # ── Stats card ────────────────────────────────────────────────────────────

    async def _handle_stats_card(self, call: CallbackQuery) -> None:
        user_id = call.from_user.id
        chat_id = call.message.chat.id
        msg_id = call.message.message_id
        await self.bot.answer_callback_query(call.id)
        stats = await user_store.get_stats(user_id)
        kb = InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton(f"🏠  {sc('Back')}", callback_data="nex:menu:global"))
        await safe_edit(self.bot, chat_id, msg_id, build_stats_msg(stats), kb)

    # ── Back to home menu ─────────────────────────────────────────────────────

    async def _handle_menu(self, call: CallbackQuery) -> None:
        await self.bot.answer_callback_query(call.id)
        await self.start_hdlr.show_home(
            call.from_user.id, call.message.chat.id, call.message.message_id,
        )
