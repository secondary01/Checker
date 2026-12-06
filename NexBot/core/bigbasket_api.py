"""NexBot — BigBasket checker API wrapper.

Wraps bigbasket_check.py into the same interface as MyntraChecker:
  - check_number(mobile) → {"status": "REGISTERED"|"NOT_REGISTERED"|"UNKNOWN"|"ERROR", ...}
  - startup()  → ready when a saved session exists, else via the browser engine
  - shutdown() → no-op (no persistent Chrome context)
  - is_ready   → True when a saved session exists or the browser engine is available

HTTP-first when a saved session (bb_state.json) exists; otherwise the shared
browser engine (Playwright Chromium via the configured proxy) answers. A saved
session is only a speed-up, not a requirement — BigBasket no longer needs one.
"""
from __future__ import annotations

import asyncio
import logging
import os
from pathlib import Path
from typing import Any, Dict

import os
logger = logging.getLogger(__name__)

# Resolve bb_state.json relative to the NexChecker root (one level above NexBot)
_NEXCHECKER_DIR = Path(__file__).resolve().parent.parent.parent
_candidate_bb_state = _NEXCHECKER_DIR / "sessions" / "bb_state.json"
if not _candidate_bb_state.exists():
    _candidate_bb_state = _NEXCHECKER_DIR / "bb_state.json"
_BB_STATE_FILE  = Path(os.getenv("BB_STATE_FILE", str(_candidate_bb_state)))


class BigBasketChecker:
    """Manages BigBasket registration checks.

    Delegates to check_bigbasket() from bigbasket_check.py.
    Uses asyncio.Lock to serialise concurrent checks (the HTTP client is
    stateless, but the file-system state load is cheap — keep it simple).
    """

    def __init__(self) -> None:
        self._lock  = asyncio.Lock()
        self._ready = False

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    async def startup(self) -> None:
        """Ready when a saved session exists, else via the browser engine."""
        if _BB_STATE_FILE.exists():
            self._ready = True
            logger.info("[BigBasket] Ready — state file found: %s", _BB_STATE_FILE.name)
            return
        # No saved session: the shared browser engine (Playwright Chromium via
        # the configured proxy) answers instead. A saved session is only a
        # speed-up, not a requirement.
        try:
            import playwright  # noqa: F401
        except Exception:
            self._ready = False
            logger.warning(
                "[BigBasket] bb_state.json NOT found at %s and Playwright is "
                "not installed — BigBasket checker will return BLOCKED until "
                "the file exists.",
                _BB_STATE_FILE,
            )
            return
        self._ready = True
        logger.info(
            "[BigBasket] Ready — no state file, will use browser engine "
            "(run bb_save_state.py once for faster checks)."
        )

    async def shutdown(self) -> None:
        """No-op — BigBasket has no persistent browser context to close."""
        self._ready = False

    # ── Check ─────────────────────────────────────────────────────────────────

    async def _browser_fallback(self, mobile: str) -> Dict[str, Any]:
        """Answer with the shared browser engine (Playwright Chromium + proxy)."""
        import sys
        nexchecker_root = str(_NEXCHECKER_DIR)
        checkers_str = str(_NEXCHECKER_DIR / "checkers")
        for p in (nexchecker_root, checkers_str):
            if p not in sys.path:
                sys.path.insert(0, p)
        try:
            from checkers.generic_login_check import check_service  # type: ignore
        except ImportError:
            from generic_login_check import check_service  # type: ignore
        return await check_service("bigbasket", mobile)

    async def check_number(self, mobile: str) -> Dict[str, Any]:
        """Check a single mobile number against BigBasket.

        Returns a dict with at minimum:
          {"status": "REGISTERED" | "NOT_REGISTERED" | "UNKNOWN" | "ERROR" | "BLOCKED"}
        """
        # Re-check state file on every call so a late-added file is picked up
        # without needing a bot restart.
        if not _BB_STATE_FILE.exists():
            # No saved session: answer with the shared browser engine instead
            # of BLOCKED. A saved session is only a speed-up, not a requirement.
            try:
                fallback = await self._browser_fallback(mobile)
            except Exception as exc:
                logger.error("[BigBasket] browser fallback error: %s", exc)
                return {"status": "ERROR", "mobile": mobile, "error": str(exc)}
            if str(fallback.get("status")) in ("REGISTERED", "NOT_REGISTERED"):
                return fallback
            return {
                "status": "BLOCKED",
                "mobile": mobile,
                "error": "No saved session and browser engine could not determine status",
            }

        self._ready = True

        async with self._lock:
            try:
                # Lazy import — bigbasket_check.py lives in the NexChecker root,
                # which is on sys.path via bot.py's ROOT insertion.
                import sys
                nexchecker_root = str(_NEXCHECKER_DIR)
                checkers_str = str(_NEXCHECKER_DIR / "checkers")
                for p in (nexchecker_root, checkers_str):
                    if p not in sys.path:
                        sys.path.insert(0, p)
                try:
                    from checkers.bigbasket_check import check_bigbasket  # type: ignore
                except ImportError:
                    from bigbasket_check import check_bigbasket  # type: ignore
                result = await check_bigbasket(mobile)
                if str(result.get("status")) not in ("REGISTERED", "NOT_REGISTERED"):
                    # No saved session: answer with the shared browser engine.
                    fallback = await self._browser_fallback(mobile)
                    if str(fallback.get("status")) in ("REGISTERED", "NOT_REGISTERED"):
                        return fallback
                return result
            except Exception as exc:
                logger.error("[BigBasket] check_number error: %s", exc)
                return {"status": "ERROR", "mobile": mobile, "error": str(exc)}

    # ── Properties ────────────────────────────────────────────────────────────

    @property
    def is_ready(self) -> bool:
        return self._ready


# ── Module singleton ──────────────────────────────────────────────────────────
bigbasket_checker = BigBasketChecker()
