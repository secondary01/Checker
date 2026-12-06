"""NexBot — Text formatting helpers.

No API key, no buying, no third-party service — every feature is open to
everyone. Only the helpers the direct-check bot actually uses live here.
"""
from __future__ import annotations
from datetime import datetime

# ── Unicode small-caps map ────────────────────────────────────────────────────
_SC: dict[str, str] = {
    "a": "ᴀ", "b": "ʙ", "c": "ᴄ", "d": "ᴅ", "e": "ᴇ", "f": "ғ",
    "g": "ɢ", "h": "ʜ", "i": "ɪ", "j": "ᴊ", "k": "ᴋ", "l": "ʟ",
    "m": "ᴍ", "n": "ɴ", "o": "ᴏ", "p": "ᴘ", "q": "Q", "r": "ʀ",
    "s": "ꜱ", "t": "ᴛ", "u": "ᴜ", "v": "ᴠ", "w": "ᴡ", "x": "x",
    "y": "ʏ", "z": "ᴢ",
}


def small_caps(text: str) -> str:
    """Convert all lowercase ASCII letters to Unicode small-caps glyphs."""
    return "".join(_SC.get(c, c) for c in text)


def sc(text: str) -> str:
    """Shorthand alias for small_caps()."""
    return small_caps(text)


def blockquote(text: str) -> str:
    """Wrap text in a Telegram HTML blockquote element."""
    return f"<blockquote>{text}</blockquote>"


def code(text: str) -> str:
    return f"<code>{text}</code>"


def bold(text: str) -> str:
    return f"<b>{text}</b>"


# ── Phone formatting ──────────────────────────────────────────────────────────

def format_phone(number: str | int) -> str:
    """Format to +91 XXXXX XXXXX."""
    digits = "".join(c for c in str(number) if c.isdigit())
    if len(digits) > 10:
        digits = digits[-10:]
    if len(digits) == 10:
        return f"+91 {digits[:5]} {digits[5:]}"
    return f"+{digits}"


def extract_10(number: str | int) -> str:
    """Return the last 10 digits (strips country prefix)."""
    digits = "".join(c for c in str(number) if c.isdigit())
    return digits[-10:] if len(digits) >= 10 else digits


# ── Timestamp ─────────────────────────────────────────────────────────────────

def now_time() -> str:
    return datetime.now().strftime("%I:%M %p").lstrip("0")


# ── Structured message builders ───────────────────────────────────────────────

def build_welcome_msg() -> str:
    return (
        f"🤖  <b>Nᴇxᴄʜᴇᴄᴋᴇʀ</b>\n"
        f"<blockquote>{sc('Multi-Platform Registration Checker.')}\n"
        f"{sc('Check any number on every platform — free for everyone.')}</blockquote>"
    )


def build_stats_msg(stats: dict) -> str:
    total     = stats.get("total_checks", 0)
    reg       = stats.get("registered_found", 0)
    not_reg   = stats.get("not_registered_found", 0)
    cancelled = stats.get("cancelled", 0)
    return (
        f"📊  <b>{sc('Your Stats')}</b>\n\n"
        f"<blockquote>"
        f"├  {sc('Total Checks')}:       <code>{total}</code>\n"
        f"├  ✅ {sc('Registered')}:       <code>{reg}</code>\n"
        f"├  🛑 {sc('Not Registered')}:   <code>{not_reg}</code>\n"
        f"└  🔄 {sc('Cancelled')}:        <code>{cancelled}</code>"
        f"</blockquote>"
    )
