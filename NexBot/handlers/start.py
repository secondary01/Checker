"""NexBot — /start, /mystats, /help handler + GDX-style reply keyboard + Buy.

No API key is needed anywhere: pick a platform, send a 10-digit mobile
number, and the bot reports REGISTERED / NOT_REGISTERED / UNKNOWN for
that number directly. Number purchase (buying NexNum virtual numbers)
only works when the server has NEXNUM_API_KEY configured; the bot
never asks a user for a key.

Reply keyboard (copied from the GDX CPA bot's build_main_menu_keyboard):
rows of 2 coloured KeyboardButtons, placeholder text, no is_persistent —
it rides on /start and on every plain-message reply. Button presses are
plain text, routed in bot.py catch_text to these same handlers.
"""
from __future__ import annotations

import inspect
import logging
import os

import sys
from pathlib import Path

_NEXBOT_ROOT = Path(__file__).resolve().parent.parent
_ROOT = _NEXBOT_ROOT.parent
for _p in (str(_NEXBOT_ROOT), str(_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from telebot.async_telebot import AsyncTeleBot
from telebot.types import (
    InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton,
    Message, ReplyKeyboardMarkup, WebAppInfo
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

# ── Server-side NexNum key (same source as handlers/checker.py) ─────────────
# The ONLY key the buy flow uses. When empty, buying is unavailable.
SERVER_NEXNUM_KEY: str = os.environ.get("NEXNUM_API_KEY", "")

# ── Reply-keyboard button labels (GDX CPA style) ─────────────────────────────
BTN_WEBAPP = "🚀 Open WebApp"
BTN_CHECK  = "🔍 Check Number"
BTN_BUY    = "🛒 Buy Number"
BTN_STATS  = "📊 My Stats"
BTN_HELP   = "❓ Help"
BTN_MENU   = "🏠 Main Menu"

# telebot gained the `style` field on KeyboardButton only in newer versions —
# same inspect guard the GDX CPA bot uses, so old versions just get plain buttons.
_KB_SUPPORTS_STYLE = "style" in inspect.signature(KeyboardButton.__init__).parameters


def styled_kb_btn(text: str, style: str | None = None) -> KeyboardButton:
    if style and _KB_SUPPORTS_STYLE:
        return KeyboardButton(text=text, style=style)
    return KeyboardButton(text=text)


def _webapp_kb_btn() -> KeyboardButton:
    """Reply-keyboard button that opens the WebApp (never sends text)."""
    if _KB_SUPPORTS_STYLE:
        return KeyboardButton(text=BTN_WEBAPP, web_app=WebAppInfo(url=WEBAPP_URL), style="primary")
    return KeyboardButton(text=BTN_WEBAPP, web_app=WebAppInfo(url=WEBAPP_URL))


def build_main_menu_keyboard() -> ReplyKeyboardMarkup:
    """GDX-CPA style persistent reply keyboard: rows of 2 coloured buttons.

    No is_persistent — once sent it stays under the chat until replaced.
    The WebApp button opens the Mini App; the rest send their label as
    plain text and are routed in bot.py catch_text.
    """
    rows = [
        [
            _webapp_kb_btn(),                            # Mini App (web_app)
            styled_kb_btn(BTN_CHECK, style="primary"),   # Blue
        ],
        [
            styled_kb_btn(BTN_BUY, style="success"),     # Solid Green
            styled_kb_btn(BTN_STATS, style="primary"),   # Blue
        ],
        [
            styled_kb_btn(BTN_HELP, style="primary"),    # Blue
            styled_kb_btn(BTN_MENU, style="primary"),    # Blue
        ],
    ]
    # NOTE: GDX CPA passes `rows` positionally, but Checker's telebot
    # (>=4.22) takes `keyboard` as a keyword — positional rows would bind
    # to `resize_keyboard` and crash. Pass it by keyword.
    return ReplyKeyboardMarkup(
        keyboard=rows,
        resize_keyboard=True,
        input_field_placeholder="Select an option from the menu...",
    )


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
        # GDX-style persistent reply keyboard, on its own message so the
        # welcome keeps its inline platform buttons too.
        await self.bot.send_message(
            message.chat.id,
            f"📋  <b>{sc('Main Menu')}</b>\n\n{sc('Choose An Option From The Menu Below.')}",
            reply_markup=build_main_menu_keyboard(),
            parse_mode="HTML",
        )

    # ── /mystats ──────────────────────────────────────────────────────────────

    async def handle_mystats(self, message: Message) -> None:
        stats = await user_store.get_stats(message.from_user.id)
        await self.bot.send_message(
            message.chat.id, build_stats_msg(stats), parse_mode="HTML",
            reply_markup=build_main_menu_keyboard(),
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
            reply_markup=build_main_menu_keyboard(),
        )

    # ── 🔍 Check Number (reply-keyboard button / picker) ──────────────────────

    async def handle_check(self, message: Message) -> None:
        """'🔍 Check Number' keyboard button — pick a platform, then send the number."""
        await self.bot.send_message(
            message.chat.id,
            (
                f"<b>{sc('Check A Number')}</b>\n\n"
                f"{sc('Pick A Platform, Then Send The 10-Digit Mobile Number.')}"
            ),
            reply_markup=_home_markup(),
            parse_mode="HTML",
        )

    # ── 🛒 Buy Number (reply-keyboard button / /buy) ──────────────────────────

    async def handle_buy(self, message: Message) -> None:
        """'🛒 Buy Number' — platform picker for the buy-a-number loop.

        Server key only. With no key configured, say so honestly and
        never ask the user for a key.
        """
        if not SERVER_NEXNUM_KEY:
            await self.bot.send_message(
                message.chat.id,
                (
                    f"🛒  <b>{sc('Buy Number')}</b>\n\n"
                    f"<blockquote>{sc('Number purchase is unavailable — no server NexNum key is configured.')}</blockquote>"
                ),
                parse_mode="HTML",
                reply_markup=build_main_menu_keyboard(),
            )
            return
        await self.bot.send_message(
            message.chat.id,
            (
                f"🛒  <b>{sc('Buy Number')}</b>\n\n"
                f"<blockquote>"
                f"{sc('Pick A Platform To Buy A Virtual Number For.')}\n"
                f"{sc('Choose A Filter Next — Registered, Not Registered Or Any.')}"
                f"</blockquote>"
            ),
            reply_markup=_buy_picker_markup(),
            parse_mode="HTML",
        )

    async def show_buy_picker_callback(self, call) -> None:
        """Called from CallbackHandler when the [🛒 Buy Number] inline button is tapped."""
        if not SERVER_NEXNUM_KEY:
            await self.bot.answer_callback_query(
                call.id,
                "Number purchase is unavailable — no server NexNum key is configured.",
                show_alert=True,
            )
            return
        await self.bot.answer_callback_query(call.id)
        await self.bot.edit_message_text(
            chat_id=call.message.chat.id, message_id=call.message.message_id,
            text=(
                f"🛒  <b>{sc('Buy Number')}</b>\n\n"
                f"<blockquote>"
                f"{sc('Pick A Platform To Buy A Virtual Number For.')}\n"
                f"{sc('Choose A Filter Next — Registered, Not Registered Or Any.')}"
                f"</blockquote>"
            ),
            reply_markup=_buy_picker_markup(),
            parse_mode="HTML",
        )

    async def show_home_callback(self, call) -> None:
        """[🏠 Main Menu] inline button — edit the message back to the welcome screen."""
        await self.bot.answer_callback_query(call.id)
        await self.bot.edit_message_text(
            chat_id=call.message.chat.id, message_id=call.message.message_id,
            text=build_welcome_msg(False),
            reply_markup=_home_markup(),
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
    kb.add(InlineKeyboardButton(f"🛒  {sc('Buy Number')}", callback_data="nex:buy_menu:global"))
    kb.row(
        InlineKeyboardButton(f"📊  {sc('My Stats')}", callback_data="nex:stats_card:myntra"),
    )
    return kb


def _buy_picker_markup() -> InlineKeyboardMarkup:
    """Platform picker for buying — each button opens that platform's buy menu."""
    kb = InlineKeyboardMarkup(row_width=1)
    try:
        try:
            from NexBot.utils.platforms import get_platforms
        except ImportError:
            from utils.platforms import get_platforms  # type: ignore
        for p in get_platforms().values():
            kb.add(InlineKeyboardButton(
                f"{p.icon}  {sc(p.label + ' Checker')}",
                callback_data=f"nex:buy:{p.key}",
            ))
    except Exception:
        kb.add(InlineKeyboardButton(f"📦  {sc('Myntra Checker')}", callback_data="nex:buy:myntra"))
    kb.add(InlineKeyboardButton(f"🏠  {sc('Main Menu')}", callback_data="nex:home:global"))
    return kb
