"""NexBot — Generic adapter for the remaining platform engines.

The bot expects every platform checker to expose the same small interface:

    await checker.startup()
    await checker.check_number("9876543210") -> {"status": ..., "registered": bool, "fresh": bool}
    await checker.shutdown()
    checker.is_ready

Myntra already ships a rich client in ``core/myntra_api.py``. The other
engines live in ``checkers/*_check.py`` as plain functions, so this module
wraps them without touching those files.

Imports are defensive: a missing optional dependency (for example Playwright)
only disables that one platform instead of breaking the whole bot.
"""
from __future__ import annotations

import asyncio
import inspect
import logging
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger(__name__)

_NEXCHECKER_ROOT = Path(__file__).resolve().parent.parent.parent
for _p in (str(_NEXCHECKER_ROOT), str(_NEXCHECKER_ROOT / "checkers")):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _load(module_name: str, func_name: str) -> Optional[Callable[..., Any]]:
    """Import ``checkers.<module_name>.<func_name>`` or return None."""
    try:
        module = __import__(f"checkers.{module_name}", fromlist=[func_name])
        return getattr(module, func_name)
    except Exception as exc:  # optional dependency or syntax problem
        logger.warning("[PlatformCheckers] %s unavailable: %s", module_name, exc)
        return None


class FunctionChecker:
    """Expose a ``check_<platform>(mobile)`` function as a bot checker."""

    def __init__(self, key: str, module_name: str, func_name: str) -> None:
        self.key = key
        self._fn = _load(module_name, func_name)
        self._ready = self._fn is not None

    async def startup(self) -> None:
        self._ready = self._fn is not None
        if not self._ready:
            logger.warning("[%s] engine function not importable — platform disabled", self.key)

    async def shutdown(self) -> None:
        self._ready = False

    async def check_number(self, mobile: str) -> Dict[str, Any]:
        if self._fn is None:
            return {
                "status": "ERROR",
                "mobile": mobile,
                "error": f"{self.key} engine is not installed on this server",
                "registered": False,
                "fresh": False,
            }
        try:
            if inspect.iscoroutinefunction(self._fn):
                res = await self._fn(mobile)
            else:
                res = await asyncio.to_thread(self._fn, mobile)
                if asyncio.iscoroutine(res):
                    res = await res
        except Exception as exc:
            logger.error("[%s] check failed: %s", self.key, exc)
            return {
                "status": "ERROR",
                "mobile": mobile,
                "error": f"{type(exc).__name__}: {exc}",
                "registered": False,
                "fresh": False,
            }

        if not isinstance(res, dict):
            return {
                "status": "REGISTERED" if res else "NOT_REGISTERED",
                "mobile": mobile,
                "registered": bool(res),
                "fresh": not bool(res),
            }

        status = str(res.get("status", "UNKNOWN")).upper()
        if "registered" not in res and status in ("REGISTERED", "NOT_REGISTERED"):
            res["registered"] = status == "REGISTERED"
            res["fresh"] = status == "NOT_REGISTERED"
        res.setdefault("fresh", res.get("registered") is False and status == "NOT_REGISTERED")
        return res

    @property
    def is_ready(self) -> bool:
        return self._ready


meesho_checker = FunctionChecker("meesho", "meesho_check", "check_meesho")
amazon_checker = FunctionChecker("amazon", "amazon_check", "check_amazon")
swiggy_checker = FunctionChecker("swiggy", "swiggy_check", "check_swiggy")
zepto_checker = FunctionChecker("zepto", "zepto_check", "check_zepto")

# Extra services — all driven by the shared browser engine in
# checkers/generic_login_check.py.
ajio_checker = FunctionChecker("ajio", "generic_login_check", "check_ajio")
nykaa_checker = FunctionChecker("nykaa", "generic_login_check", "check_nykaa")
blinkit_checker = FunctionChecker("blinkit", "generic_login_check", "check_blinkit")
jiomart_checker = FunctionChecker("jiomart", "generic_login_check", "check_jiomart")
dominos_checker = FunctionChecker("dominos", "generic_login_check", "check_dominos")
toing_checker = FunctionChecker("toing", "generic_login_check", "check_toing")
rapido_checker = FunctionChecker("rapido", "generic_login_check", "check_rapido")
