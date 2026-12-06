"""NexBot — Platform Registry.

Adding a new platform (e.g. Swiggy) is a 2-step process:
  1. Create core/swiggy_api.py  →  class with check_number() / startup() / shutdown() / is_ready
  2. Add a PlatformDef entry in _build_platforms() below

bot.py, callbacks.py, formatting.py, start.py all adapt automatically.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# ── Platform definition ───────────────────────────────────────────────────────

@dataclass
class PlatformDef:
    key:          str   # unique slug: "myntra", "bigbasket"
    label:        str   # display name: "Myntra", "BigBasket"
    icon:         str   # emoji icon: "📦", "🛒"
    flag:         str   # flag emoji: "🇮🇳"
    service_code: str   # NexNum OTP service code: "nl", "bb"
    country_code: str   # NexNum country code: "22" = India
    command:      str   # Telegram /command (no slash)
    description:  str   # short description for /help and BotCommand list
    checker:      Any   # API singleton: .check_number(mobile) / .startup() / .shutdown() / .is_ready
    needs_warmup: bool = True  # True = Playwright Chrome warmup needed at startup


# ── Registry builder (lazy — avoids circular imports at module load) ───────────

_PLATFORMS: dict[str, PlatformDef] | None = None


def _build_platforms() -> dict[str, PlatformDef]:
    import os

    from core.myntra_api import myntra_checker
    from core.bigbasket_api import bigbasket_checker
    from core.flipkart_api import flipkart_checker
    from core.zomato_api import zomato_checker
    from core.platform_checkers import (
        ajio_checker,
        amazon_checker,
        blinkit_checker,
        dominos_checker,
        jiomart_checker,
        meesho_checker,
        nykaa_checker,
        rapido_checker,
        swiggy_checker,
        toing_checker,
        zepto_checker,
    )
    from utils.config import (
        BIGBASKET_SERVICE_CODE, FLIPKART_SERVICE_CODE, MYNTRA_SERVICE_CODE,
        ZOMATO_SERVICE_CODE,
    )

    return {
        "myntra": PlatformDef(
            key          = "myntra",
            label        = "Myntra",
            icon         = "📦",
            flag         = "🇮🇳",
            service_code = MYNTRA_SERVICE_CODE,
            country_code = "22",
            command      = "myntra",
            description  = "Myntra registration checker",
            checker      = myntra_checker,
            needs_warmup = False,
        ),
        "bigbasket": PlatformDef(
            key          = "bigbasket",
            label        = "BigBasket",
            icon         = "🥬",
            flag         = "🇮🇳",
            service_code = BIGBASKET_SERVICE_CODE,
            country_code = "22",
            command      = "bigbasket",
            description  = "BigBasket registration checker",
            checker      = bigbasket_checker,
            needs_warmup = False,
        ),

        "flipkart": PlatformDef(
            key          = "flipkart",
            label        = "Flipkart",
            icon         = "🛍",
            flag         = "🇮🇳",
            service_code = FLIPKART_SERVICE_CODE,
            country_code = "22",
            command      = "flipkart",
            description  = "Flipkart registration checker",
            checker      = flipkart_checker,
            needs_warmup = False,
        ),
        "zomato": PlatformDef(
            key          = "zomato",
            label        = "Zomato",
            icon         = "🍽",
            flag         = "🇮🇳",
            service_code = ZOMATO_SERVICE_CODE,
            country_code = "22",
            command      = "zomato",
            description  = "Zomato registration checker",
            checker      = zomato_checker,
            needs_warmup = False,
        ),
        "meesho": PlatformDef(
            key          = "meesho",
            label        = "Meesho",
            icon         = "🛒",
            flag         = "🇮🇳",
            service_code = os.getenv("MEESHO_SERVICE_CODE", "me"),
            country_code = "22",
            command      = "meesho",
            description  = "Meesho registration checker",
            checker      = meesho_checker,
            needs_warmup = False,
        ),
        "amazon": PlatformDef(
            key          = "amazon",
            label        = "Amazon",
            icon         = "📦",
            flag         = "🇮🇳",
            service_code = os.getenv("AMAZON_SERVICE_CODE", "am"),
            country_code = "22",
            command      = "amazon",
            description  = "Amazon registration checker",
            checker      = amazon_checker,
            needs_warmup = False,
        ),
        "swiggy": PlatformDef(
            key          = "swiggy",
            label        = "Swiggy",
            icon         = "🛵",
            flag         = "🇮🇳",
            service_code = os.getenv("SWIGGY_SERVICE_CODE", "sw"),
            country_code = "22",
            command      = "swiggy",
            description  = "Swiggy registration checker",
            checker      = swiggy_checker,
            needs_warmup = False,
        ),
        "zepto": PlatformDef(
            key          = "zepto",
            label        = "Zepto",
            icon         = "⚡",
            flag         = "🇮🇳",
            service_code = os.getenv("ZEPTO_SERVICE_CODE", "zp"),
            country_code = "22",
            command      = "zepto",
            description  = "Zepto registration checker",
            checker      = zepto_checker,
            needs_warmup = False,
        ),
        "ajio": PlatformDef(
            key          = "ajio",
            label        = "AJIO",
            icon         = "👕",
            flag         = "🇮🇳",
            service_code = os.getenv("AJIO_SERVICE_CODE", "aj"),
            country_code = "22",
            command      = "ajio",
            description  = "AJIO registration checker",
            checker      = ajio_checker,
            needs_warmup = False,
        ),
        "nykaa": PlatformDef(
            key          = "nykaa",
            label        = "Nykaa",
            icon         = "💄",
            flag         = "🇮🇳",
            service_code = os.getenv("NYKAA_SERVICE_CODE", "ny"),
            country_code = "22",
            command      = "nykaa",
            description  = "Nykaa registration checker",
            checker      = nykaa_checker,
            needs_warmup = False,
        ),
        "blinkit": PlatformDef(
            key          = "blinkit",
            label        = "Blinkit",
            icon         = "🟢",
            flag         = "🇮🇳",
            service_code = os.getenv("BLINKIT_SERVICE_CODE", "bl"),
            country_code = "22",
            command      = "blinkit",
            description  = "Blinkit registration checker",
            checker      = blinkit_checker,
            needs_warmup = False,
        ),
        "jiomart": PlatformDef(
            key          = "jiomart",
            label        = "JioMart",
            icon         = "🧺",
            flag         = "🇮🇳",
            service_code = os.getenv("JIOMART_SERVICE_CODE", "jm"),
            country_code = "22",
            command      = "jiomart",
            description  = "JioMart registration checker",
            checker      = jiomart_checker,
            needs_warmup = False,
        ),
        "dominos": PlatformDef(
            key          = "dominos",
            label        = "Domino's",
            icon         = "🍕",
            flag         = "🇮🇳",
            service_code = os.getenv("DOMINOS_SERVICE_CODE", "dm"),
            country_code = "22",
            command      = "dominos",
            description  = "Domino's registration checker",
            checker      = dominos_checker,
            needs_warmup = False,
        ),
        "toing": PlatformDef(
            key          = "toing",
            label        = "Toing",
            icon         = "🥡",
            flag         = "🇮🇳",
            service_code = os.getenv("TOING_SERVICE_CODE", "tg"),
            country_code = "22",
            command      = "toing",
            description  = "Toing (Swiggy) registration checker",
            checker      = toing_checker,
            needs_warmup = False,
        ),
        "rapido": PlatformDef(
            key          = "rapido",
            label        = "Rapido",
            icon         = "🏍️",
            flag         = "🇮🇳",
            service_code = os.getenv("RAPIDO_SERVICE_CODE", "rp"),
            country_code = "22",
            command      = "rapido",
            description  = "Rapido registration checker",
            checker      = rapido_checker,
            needs_warmup = False,
        ),
    }


def get_platforms() -> dict[str, PlatformDef]:
    """Return the platform registry (built once, cached)."""
    global _PLATFORMS
    if _PLATFORMS is None:
        _PLATFORMS = _build_platforms()
    return _PLATFORMS


def get_platform(key: str) -> PlatformDef | None:
    """Look up a platform by key; returns None if not found."""
    return get_platforms().get(key)
