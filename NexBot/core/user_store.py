"""
NexBot — Simple per-user JSON store.

Directory structure:
  data/users/{user_id}/
    └── info.json              ← User profile, preferences, stats

No API key, no orders, no buying — just per-user check statistics and
preferences. Async file I/O via asyncio.to_thread with per-user locks.
"""
from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional

from utils.config import DATA_DIR

logger = logging.getLogger(__name__)

# Per-user async lock to prevent race conditions during file updates
_locks: Dict[int, asyncio.Lock] = {}


def _get_lock(user_id: int) -> asyncio.Lock:
    if user_id not in _locks:
        _locks[user_id] = asyncio.Lock()
    return _locks[user_id]


# ── Path Resolvers ────────────────────────────────────────────────────────────

def _user_dir(user_id: int) -> Path:
    return DATA_DIR / str(user_id)


def _info_path(user_id: int) -> Path:
    return _user_dir(user_id) / "info.json"


# ── Default Schema ────────────────────────────────────────────────────────────

def _default_info(user_id: int) -> Dict[str, Any]:
    return {
        "user_id": user_id,
        "preferences": {},
        "stats": {
            "total_checks": 0,
            "registered_found": 0,
            "not_registered_found": 0,
            "cancelled": 0,
        },
    }


# ── Sync Helpers (Run via asyncio.to_thread) ──────────────────────────────────

def _read_json_sync(path: Path) -> Optional[Dict[str, Any]]:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        logger.warning("Corrupt JSON file %s: %s", path, exc)
        return None


def _write_json_sync(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


# ── Public API ────────────────────────────────────────────────────────────────

async def load_user_info(user_id: int) -> Dict[str, Any]:
    """Load user info; returns defaults when no file exists yet."""
    data = await asyncio.to_thread(_read_json_sync, _info_path(user_id))
    if data is None:
        return _default_info(user_id)
    return data


async def save_user_info(user_id: int, data: Dict[str, Any]) -> None:
    """Save user info atomically."""
    async with _get_lock(user_id):
        await asyncio.to_thread(_write_json_sync, _info_path(user_id), data)


async def set_preference(user_id: int, key: str, value: Any) -> None:
    async with _get_lock(user_id):
        info = await load_user_info(user_id)
        info.setdefault("preferences", {})[key] = value
        await asyncio.to_thread(_write_json_sync, _info_path(user_id), info)


async def get_preference(user_id: int, key: str, default: Any = None) -> Any:
    info = await load_user_info(user_id)
    return info.get("preferences", {}).get(key, default)


async def get_stats(user_id: int) -> Dict[str, Any]:
    info = await load_user_info(user_id)
    return info.get("stats", {})


async def increment_stat(user_id: int, status: str) -> None:
    """Increment user stats counters."""
    async with _get_lock(user_id):
        info = await load_user_info(user_id)
        stats = info.setdefault("stats", {
            "total_checks": 0, "registered_found": 0,
            "not_registered_found": 0, "cancelled": 0,
        })
        stats["total_checks"] = stats.get("total_checks", 0) + 1
        if status == "REGISTERED":
            stats["registered_found"] = stats.get("registered_found", 0) + 1
        elif status == "NOT_REGISTERED":
            stats["not_registered_found"] = stats.get("not_registered_found", 0) + 1
        elif status == "cancelled":
            stats["total_checks"] = max(0, stats["total_checks"] - 1)
            stats["cancelled"] = stats.get("cancelled", 0) + 1
        await asyncio.to_thread(_write_json_sync, _info_path(user_id), info)
