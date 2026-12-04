"""NexBot — /start, /mystats, /help handler.

No API key is needed anywhere: pick a platform, send a 10-digit mobile
number, and the bot reports REGISTERED / NOT_REGISTERED / UNKNOWN for
that number directly. Number purchase (buying NexNum virtual numbers)
only works when the server has NEXNUM_API_KEY configured; the bot
never asks a user for a key.
"""
from __future__ import annotations

import logging

import sys
from pathlib import Path

_NEXBOT_ROOT = Path(__file__).resolve().parent.parent
_ROOT = _NEXBOT_ROOT.parent
for _p in (str(_NEXBOT_ROOT), str(_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from telebot.async_telebot import AsyncTeleBot
from telebot.types import (
    InlineKeyboardButton, InlineKeyboardMarkup, Message, WebAppInfo
)

try:
    from NexBot.utils.config import WEBAPP_URL
    from NexBot.core import user_store
    from NexBot.utils.formatting import (
        sc, build_welcome_msg, build_stats_msg,
    )
except ImportError:
    from utils.config import WEBAPP_URL  # type: ignore
    from core import user_store  # type: ignore
    from utils.formatting import (  # type: ignore
        sc, build_welcome_msg, build_stats_msg,
    )

logger = logging.getLogger(__name__)


class StartHandler:
    def __init__(self, bot: AsyncTeleBot) -> None:
        self.bot = bot

    # ── Welcome screen ────────────────────────────────────────────────────────

    async def handle_start(self, message: Message) -> None:
        await self.bot.send_message(
            message.chat.id,
            build_welcome_msg(False),
            reply_markup=_home_markup(),
            parse_mode="HTML",
        )

    # ── /mystats ──────────────────────────────────────────────────────────────

    async def handle_mystats(self, message: Message) -> None:
        stats = await user_store.get_stats(message.from_user.id)
        await self.bot.send_message(
            message.chat.id, build_stats_msg(stats), parse_mode="HTML",
        )

    # ── /help ─────────────────────────────────────────────────────────────────

    async def handle_help(self, message: Message) -> None:
        try:
            from NexBot.utils.platforms import get_platforms
        except ImportError:
            from utils.platforms import get_platforms  # type: ignore
        platforms = get_platforms()
        platform_lines = "\n".join(
            f"  {p.icon}  <b>/{p.command}</b>  —  {p.description}"
            for p in platforms.values()
        )
        await self.bot.send_message(
            message.chat.id,
            (
                f"<b>🤖 {sc('NexChecker Help')}</b>\n\n"
                f"<b>{sc('Platforms')}:</b>\n"
                f"<blockquote>{platform_lines}</blockquote>\n\n"
                f"<b>{sc('How It Works')}:</b>\n"
                f"<blockquote>"
                f"1. {sc('Pick a platform from the main menu or tap')} <b>/{sc('platform')}</b>\n"
                f"2. {sc('Send the 10-digit mobile number you want to check')}\n"
                f"3. {sc('The bot reports Registered, Not Registered or Unknown — instantly, no key needed')}"
                f"</blockquote>\n\n"
                f"<b>{sc('Note')}:</b> "
                f"{sc('Buying virtual numbers is unavailable unless the server has its own NexNum key configured.')}"
            ),
            parse_mode="HTML",
        )

    # ── /webapp /app shortcut ────────────────────────────────────────────────
    async def handle_webapp(self, message: Message) -> None:
        """Send an inline button to launch the WebApp directly."""
        kb = InlineKeyboardMarkup(row_width=1)
        kb.add(InlineKeyboardButton(f"🚀  {sc('Open NexChecker WebApp')}", web_app=WebAppInfo(url=WEBAPP_URL)))
        await self.bot.send_message(
            message.chat.id,
            (
                f"<blockquote><b>🌐 {sc('NexChecker WebApp')}</b></blockquote>\n\n"
                f"{sc('Tap Below To Launch The Multi-Brand Zero-Otp Verification App Inside Telegram.')}"
            ),
            reply_markup=kb,
            parse_mode="HTML",
        )


# ── Home markup (dynamic — one button per registered platform) ────────────────

def _home_markup() -> InlineKeyboardMarkup:
    """Build main menu. WebApp button + one button per platform + My Stats."""
    kb = InlineKeyboardMarkup(row_width=1)
    # Prominent WebApp button at top for 1-tap launch
    kb.add(InlineKeyboardButton(f"🚀  {sc('Open NexChecker WebApp')}", web_app=WebAppInfo(url=WEBAPP_URL)))
    try:
        try:
            from NexBot.utils.platforms import get_platforms
        except ImportError:
            from utils.platforms import get_platforms  # type: ignore
        for p in get_platforms().values():
            kb.add(InlineKeyboardButton(
                f"{p.icon}  {sc(p.label + ' Checker')}",
                callback_data=f"nex:open:{p.key}",
            ))
    except Exception:
        # Fallback if platform registry not yet built
        kb.add(InlineKeyboardButton(f"📦  {sc('Myntra Checker')}", callback_data="nex:open:myntra"))
    kb.row(
        InlineKeyboardButton(f"📊  {sc('My Stats')}", callback_data="nex:stats_card:myntra"),
    )
    return kb
