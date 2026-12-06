"""Tests for the simplified per-user store (info + stats + preferences only)."""
import asyncio
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "NexBot"))

import os
os.environ.setdefault("BOT_TOKEN", "test")
from NexBot.core import user_store  # noqa: E402


class TestUserStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        user_store.DATA_DIR = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_defaults_and_stats(self):
        uid = 123
        stats = asyncio.run(user_store.get_stats(uid))
        self.assertEqual(stats.get("total_checks", 0), 0)
        asyncio.run(user_store.increment_stat(uid, "REGISTERED"))
        asyncio.run(user_store.increment_stat(uid, "NOT_REGISTERED"))
        stats = asyncio.run(user_store.get_stats(uid))
        self.assertEqual(stats["total_checks"], 2)
        self.assertEqual(stats["registered_found"], 1)
        self.assertEqual(stats["not_registered_found"], 1)

    def test_preferences_roundtrip(self):
        uid = 456
        asyncio.run(user_store.set_preference(uid, "theme", "dark"))
        self.assertEqual(asyncio.run(user_store.get_preference(uid, "theme")), "dark")
        self.assertIsNone(asyncio.run(user_store.get_preference(uid, "missing")))

    def test_no_api_key_attribute(self):
        """The key system is gone — the store must not expose it."""
        self.assertFalse(hasattr(user_store, "get_api_key"))
        self.assertFalse(hasattr(user_store, "set_api_key"))
        self.assertFalse(hasattr(user_store, "delete_api_key"))


if __name__ == "__main__":
    unittest.main()
