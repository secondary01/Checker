"""NexBot — /start, /mystats, /help + Check All / direct-check handler.

No API key, no buying, no third-party service — every feature is open to
everyone. Two ways to check a number:
  1. Check All — one number, every platform at once (button or /checkall).
  2. Direct check — tap one platform (or /<platform>), send a number, get
     that platform's verdict only.

State: _waiting_checkall = {user_id: prompt_msg_id} tracks who we're waiting
a number from for Check All.
State: _waiting_direct = {user_id: (platform_key, prompt_msg_id)} tracks who
we're waiting a number from for a one-platform direct check.
"""
from __future__ import annotations

import asyncio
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
        sc, build_welcome_msg, build_stats_msg
    )
except ImportError:
    from utils.config import WEBAPP_URL  # type: ignore
    from core import user_store  # type: ignore
    from utils.formatting import (  # type: ignore
        sc, build_welcome_msg, build_stats_msg
    )

logger = logging.getLogger(__name__)

# {user_id: prompt_message_id} — we're waiting for the user to send a number for Check All
_waiting_checkall: dict[int, int] = {}

# {user_id: (platform_key, prompt_message_id)} — waiting for a number for one platform
_waiting_direct: dict[int, tuple[str, int]] = {}


def _clean_digits(text: str) -> str:
    """Normalise any pasted number to a 10-digit Indian mobile number ('' if bad)."""
    digits = "".join(c for c in (text or "") if c.isdigit())
    if digits.startswith("91") and len(digits) >= 11:
        digits = digits[2:]
    if len(digits) > 10:
        digits = digits[-10:]
    return digits if len(digits) == 10 else ""


async def run_check_all(mobile: str, timeout: float = 30.0) -> list[tuple[str, str, dict]]:
    """Check one number on every ready platform concurrently.

    Returns a list of (key, label, result_dict) in registry order. One slow or
    unconfigured platform can never hold up the rest — each gets its own timeout.
    """
    try:
        try:
            from NexBot.utils.platforms import get_platforms
        except ImportError:
            from utils.platforms import get_platforms  # type: ignore
        platforms = get_platforms()
    except Exception as exc:
        logger.error("[CheckAll] platform registry unavailable: %s", exc)
        return []

    items = []
    for key, platform in platforms.items():
        checker = getattr(platform, "checker", None)
        if checker is None:
            continue
        if not getattr(checker, "is_ready", True):
            continue
        items.append((key, platform.label, checker))

    async def _one(key: str, label: str, checker) -> tuple[str, str, dict]:
        try:
            res = await asyncio.wait_for(checker.check_number(mobile), timeout=timeout)
        except asyncio.TimeoutError:
            res = {"status": "TIMEOUT", "error": f"{label} did not answer in {timeout:.0f}s"}
        except Exception as exc:
            res = {"status": "ERROR", "error": f"{type(exc).__name__}: {exc}"}
        if not isinstance(res, dict):
            res = {"status": "REGISTERED" if res else "NOT_REGISTERED"}
        return key, label, res

    return await asyncio.gather(*(_one(k, lbl, c) for k, lbl, c in items))


async def run_direct_check(platform_key: str, mobile: str, timeout: float = 30.0) -> tuple[str, dict] | None:
    """Check one number on one platform directly. Returns (label, result) or None."""
    try:
        try:
            from NexBot.utils.platforms import get_platforms
        except ImportError:
            from utils.platforms import get_platforms  # type: ignore
        platform = get_platforms().get(platform_key)
    except Exception as exc:
        logger.error("[DirectCheck] platform registry unavailable: %s", exc)
        return None
    if platform is None:
        return None
    checker = getattr(platform, "checker", None)
    if checker is None:
        return (platform.label, {"status": "ERROR", "error": "Checker not available"})
    try:
        res = await asyncio.wait_for(checker.check_number(mobile), timeout=timeout)
    except asyncio.TimeoutError:
        res = {"status": "TIMEOUT", "error": f"{platform.label} did not answer in {timeout:.0f}s"}
    except Exception as exc:
        res = {"status": "ERROR", "error": f"{type(exc).__name__}: {exc}"}
    if not isinstance(res, dict):
        res = {"status": "REGISTERED" if res else "NOT_REGISTERED"}
    return (platform.label, res)


class StartHandler:
    def __init__(self, bot: AsyncTeleBot) -> None:
        self.bot = bot

    # ── Welcome screen ────────────────────────────────────────────────────────

    async def handle_start(self, message: Message) -> None:
        await self.bot.send_message(
            message.chat.id,
            build_welcome_msg(),
            reply_markup=_home_markup(),
            parse_mode="HTML",
        )

    async def show_home(self, user_id: int, chat_id: int, msg_id: int) -> None:
        """Edit a message back to the home menu."""
        try:
            await self.bot.edit_message_text(
                chat_id=chat_id, message_id=msg_id,
                text=build_welcome_msg(),
                reply_markup=_home_markup(),
                parse_mode="HTML",
            )
        except Exception:
            pass

    # ── Incoming message handler (called from bot.py for ALL text messages) ───

    async def handle_text_message(self, message: Message) -> bool:
        """Try to intercept the message as a Check All or direct-check number.

        Returns True if handled (suppress further processing), False otherwise.
        """
        # Check All number input takes priority over direct-check input
        if await self.handle_checkall_text(message):
            return True
        if await self.handle_direct_check_text(message):
            return True
        return False

    # ── Check All — one number, every platform, one tap ──────────────────────

    async def show_checkall_prompt(self, user_id: int, chat_id: int, msg_id: int | None = None) -> None:
        """Ask for a 10-digit number to check on every platform at once."""
        kb = InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton(f"❌  {sc('Cancel')}", callback_data="nex:checkall_cancel:global"))
        prompt_text = (
            f"<blockquote><b>🔍 {sc('Check All Platforms')}</b></blockquote>\n\n"
            f"📱  {sc('Send a 10-digit mobile number')}:\n\n"
            f"<code>9876543210</code>"
        )
        if msg_id:
            try:
                await self.bot.edit_message_text(
                    chat_id=chat_id, message_id=msg_id,
                    text=prompt_text, reply_markup=kb, parse_mode="HTML",
                )
                _waiting_checkall[user_id] = msg_id
                return
            except Exception:
                pass
        sent = await self.bot.send_message(chat_id, prompt_text, reply_markup=kb, parse_mode="HTML")
        _waiting_checkall[user_id] = sent.message_id

    async def cancel_checkall(self, user_id: int, chat_id: int, msg_id: int) -> None:
        _waiting_checkall.pop(user_id, None)
        try:
            await self.bot.edit_message_text(
                chat_id=chat_id, message_id=msg_id,
                text=f"❌  {sc('Check All cancelled.')}",
                parse_mode="HTML",
            )
        except Exception:
            pass

    async def handle_checkall_text(self, message: Message) -> bool:
        """Handle a number sent while waiting for Check All. Returns True if handled."""
        user_id = message.from_user.id
        chat_id = message.chat.id
        text = (message.text or "").strip()
        if user_id not in _waiting_checkall:
            return False
        prompt_msg_id = _waiting_checkall[user_id]
        digits = _clean_digits(text)
        # Delete the user's number message for privacy
        try:
            await self.bot.delete_message(chat_id, message.message_id)
        except Exception:
            pass
        if not digits:
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton(f"❌  {sc('Cancel')}", callback_data="nex:checkall_cancel:global"))
            try:
                await self.bot.edit_message_text(
                    chat_id=chat_id, message_id=prompt_msg_id,
                    text=(f"⚠️  <b>{sc('Invalid number.')}</b>\n\n{sc('Send a 10-digit mobile number')}:"),
                    reply_markup=kb, parse_mode="HTML",
                )
            except Exception:
                pass
            return True
        del _waiting_checkall[user_id]
        try:
            await self.bot.edit_message_text(
                chat_id=chat_id, message_id=prompt_msg_id,
                text=f"🔍  <b>{sc('Checking')} <code>{digits}</code> {sc('on all platforms…')}</b>",
                parse_mode="HTML",
            )
        except Exception:
            pass
        await self._run_and_show_checkall(chat_id, prompt_msg_id, digits, user_id=user_id)
        return True

    async def _run_and_show_checkall(self, chat_id: int, msg_id: int, digits: str, user_id: int = 0) -> None:
        """Run every platform for a number and edit msg_id with the results."""
        results = await run_check_all(digits)
        lines = [f"<blockquote><b>🔍 {sc('Check All')} — <code>{digits}</code></b></blockquote>\n"]
        reg = fresh = err = 0
        for _key, label, res in results:
            status = str(res.get("status", "UNKNOWN")).upper()
            is_reg = res.get("registered") is True or status == "REGISTERED"
            is_fresh = res.get("fresh") is True or status == "NOT_REGISTERED"
            if is_reg:
                reg += 1
                lines.append(f"✅  <b>{label}</b> — REGISTERED")
            elif is_fresh:
                fresh += 1
                lines.append(f"❌  <b>{label}</b> — NOT REGISTERED")
            else:
                err += 1
                detail = res.get("error") or status
                lines.append(f"⚠️  <b>{label}</b> — {detail}")
        if user_id:
            for _k, _lbl, _res in results:
                _st = str(_res.get("status", "UNKNOWN")).upper()
                try:
                    await user_store.increment_stat(
                        user_id,
                        "REGISTERED" if (_res.get("registered") is True or _st == "REGISTERED")
                        else ("NOT_REGISTERED" if (_res.get("fresh") is True or _st == "NOT_REGISTERED") else "ERROR"),
                    )
                except Exception:
                    pass
        if not results:
            lines.append(f"⚠️  {sc('No platform checker is ready right now.')}")
        lines.append(f"\n<b>{reg} registered • {fresh} fresh • {err} errors</b>")
        kb = InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton(f"🔍  {sc('Check Another Number')}", callback_data="nex:checkall:global"))
        try:
            await self.bot.edit_message_text(
                chat_id=chat_id, message_id=msg_id,
                text="\n".join(lines), reply_markup=kb, parse_mode="HTML",
            )
        except Exception:
            await self.bot.send_message(chat_id, "\n".join(lines), reply_markup=kb, parse_mode="HTML")

    async def handle_checkall_command(self, message: Message) -> None:
        """/checkall [number] — with a number, check it at once; otherwise prompt for one."""
        user_id = message.from_user.id
        chat_id = message.chat.id
        parts = (message.text or "").strip().split(maxsplit=1)
        digits = _clean_digits(parts[1]) if len(parts) >= 2 else ""
        if digits:
            sent = await self.bot.send_message(
                chat_id,
                f"🔍  <b>{sc('Checking')} <code>{digits}</code> {sc('on all platforms…')}</b>",
                parse_mode="HTML",
            )
            await self._run_and_show_checkall(chat_id, sent.message_id, digits, user_id=user_id)
        else:
            await self.show_checkall_prompt(user_id, chat_id)

    # ── Direct check — one number, one platform ─────────────────────────────

    async def show_direct_check_prompt(
        self, platform_key: str, user_id: int, chat_id: int, msg_id: int | None = None,
    ) -> None:
        """Ask for a 10-digit number to check on one platform."""
        try:
            try:
                from NexBot.utils.platforms import get_platforms
            except ImportError:
                from utils.platforms import get_platforms  # type: ignore
            platform = get_platforms().get(platform_key)
        except Exception:
            platform = None
        label = platform.label if platform else platform_key
        icon = platform.icon if platform else "🔍"
        kb = InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton(f"❌  {sc('Cancel')}", callback_data="nex:direct_cancel:global"))
        prompt_text = (
            f"<blockquote><b>{icon} {label} {sc('Checker')}</b></blockquote>\n\n"
            f"📱  {sc('Send a 10-digit mobile number')}:\n\n"
            f"<code>9876543210</code>"
        )
        if msg_id:
            try:
                await self.bot.edit_message_text(
                    chat_id=chat_id, message_id=msg_id,
                    text=prompt_text, reply_markup=kb, parse_mode="HTML",
                )
                _waiting_direct[user_id] = (platform_key, msg_id)
                return
            except Exception:
                pass
        sent = await self.bot.send_message(chat_id, prompt_text, reply_markup=kb, parse_mode="HTML")
        _waiting_direct[user_id] = (platform_key, sent.message_id)

    async def cancel_direct_check(self, user_id: int, chat_id: int, msg_id: int) -> None:
        _waiting_direct.pop(user_id, None)
        await self.show_home(user_id, chat_id, msg_id)

    async def handle_direct_check_text(self, message: Message) -> bool:
        """Handle a number sent while waiting for a direct check. True if handled."""
        user_id = message.from_user.id
        chat_id = message.chat.id
        text = (message.text or "").strip()
        if user_id not in _waiting_direct:
            return False
        platform_key, prompt_msg_id = _waiting_direct[user_id]
        digits = _clean_digits(text)
        # Delete the user's number message for privacy
        try:
            await self.bot.delete_message(chat_id, message.message_id)
        except Exception:
            pass
        if not digits:
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton(f"❌  {sc('Cancel')}", callback_data="nex:direct_cancel:global"))
            try:
                await self.bot.edit_message_text(
                    chat_id=chat_id, message_id=prompt_msg_id,
                    text=(f"⚠️  <b>{sc('Invalid number.')}</b>\n\n{sc('Send a 10-digit mobile number')}:"),
                    reply_markup=kb, parse_mode="HTML",
                )
            except Exception:
                pass
            return True
        del _waiting_direct[user_id]
        try:
            await self.bot.edit_message_text(
                chat_id=chat_id, message_id=prompt_msg_id,
                text=f"🔍  <b>{sc('Checking')} <code>{digits}</code>…</b>",
                parse_mode="HTML",
            )
        except Exception:
            pass
        await self._run_and_show_direct_check(chat_id, prompt_msg_id, platform_key, digits, user_id=user_id)
        return True

    async def _run_and_show_direct_check(
        self, chat_id: int, msg_id: int, platform_key: str, digits: str, user_id: int = 0,
    ) -> None:
        """Check one number on one platform and edit msg_id with the verdict."""
        result = await run_direct_check(platform_key, digits)
        if result is None:
            label, res = platform_key, {"status": "ERROR", "error": "Platform not found"}
        else:
            label, res = result
        status = str(res.get("status", "UNKNOWN")).upper()
        is_reg = res.get("registered") is True or status == "REGISTERED"
        is_fresh = res.get("fresh") is True or status == "NOT_REGISTERED"
        if is_reg:
            verdict = f"✅  <b>{label}</b> — REGISTERED"
        elif is_fresh:
            verdict = f"❌  <b>{label}</b> — NOT REGISTERED"
        else:
            detail = res.get("error") or status
            verdict = f"⚠️  <b>{label}</b> — {detail}"
        if user_id:
            try:
                await user_store.increment_stat(
                    user_id, "REGISTERED" if is_reg else ("NOT_REGISTERED" if is_fresh else "ERROR")
                )
            except Exception:
                pass
        kb = InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton(f"🔍  {sc('Check Another Number')}", callback_data=f"nex:open:{platform_key}"))
        kb.add(InlineKeyboardButton(f"⬅️  {sc('Back to Menu')}", callback_data="nex:menu:global"))
        text = (
            f"<blockquote><b>🔍 {label} — <code>{digits}</code></b></blockquote>\n\n"
            f"{verdict}"
        )
        try:
            await self.bot.edit_message_text(
                chat_id=chat_id, message_id=msg_id,
                text=text, reply_markup=kb, parse_mode="HTML",
            )
        except Exception:
            await self.bot.send_message(chat_id, text, reply_markup=kb, parse_mode="HTML")

    async def handle_direct_command(self, message: Message, platform_key: str) -> None:
        """/<platform> [number] — with a number, check it at once; otherwise prompt."""
        user_id = message.from_user.id
        chat_id = message.chat.id
        parts = (message.text or "").strip().split(maxsplit=1)
        digits = _clean_digits(parts[1]) if len(parts) >= 2 else ""
        if digits:
            sent = await self.bot.send_message(
                chat_id,
                f"🔍  <b>{sc('Checking')} <code>{digits}</code>…</b>",
                parse_mode="HTML",
            )
            await self._run_and_show_direct_check(chat_id, sent.message_id, platform_key, digits, user_id=user_id)
        else:
            await self.show_direct_check_prompt(platform_key, user_id, chat_id)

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
                f"1. {sc('Tap a platform button, or use')} <b>/checkall</b>\n"
                f"2. {sc('Send a 10-digit mobile number')}\n"
                f"3. {sc('Get the verdict right away — no key, no sign-up')}"
                f"</blockquote>"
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
                f"{sc('Tap Below To Launch The Multi-Brand Verification App Inside Telegram.')}"
            ),
            reply_markup=kb,
            parse_mode="HTML",
        )


# ── Home markup (dynamic — one button per registered platform) ────────────────

def _home_markup() -> InlineKeyboardMarkup:
    """Build main menu. WebApp button + Check All + one button per platform."""
    kb = InlineKeyboardMarkup(row_width=1)
    # Prominent WebApp button at top for 1-tap launch
    kb.add(InlineKeyboardButton(f"🚀  {sc('Open NexChecker WebApp')}", web_app=WebAppInfo(url=WEBAPP_URL)))
    kb.add(InlineKeyboardButton(f"🔍  {sc('Check All Platforms')}", callback_data="nex:checkall:global"))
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
    kb.add(InlineKeyboardButton(f"📊  {sc('My Stats')}", callback_data="nex:stats_card:global"))
    return kb
