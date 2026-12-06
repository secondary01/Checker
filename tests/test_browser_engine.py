#!/usr/bin/env python3
"""Tests for the shared browser launcher used by every browser-based engine."""

import asyncio
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("ENVIRONMENT", "testing")

ROOT = Path(__file__).resolve().parent.parent
for p in (str(ROOT), str(ROOT / "checkers")):
    if p not in sys.path:
        sys.path.insert(0, p)

from checkers import browser_engine


class _FakeChromium:
    """Fails for every option except the one we want to win."""

    def __init__(self, winner):
        self.winner = winner
        self.calls = []

    async def launch(self, **kwargs):
        self.calls.append(kwargs)
        channel = kwargs.get("channel")
        if self.winner == "chromium" and channel is None:
            return "browser:chromium"
        if channel == self.winner:
            return f"browser:{self.winner}"
        raise RuntimeError(f"distribution '{channel or 'chromium'}' is not found")


class _FakePlaywright:
    def __init__(self, winner):
        self.chromium = _FakeChromium(winner)


class BrowserEngineTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._patches = [
            mock.patch.object(browser_engine, "_browser_roots", return_value=[Path(self._tmp.name)]),
            mock.patch.object(browser_engine, "system_chrome_path", return_value=None),
            mock.patch.object(browser_engine, "system_edge_path", return_value=None),
            mock.patch.dict(os.environ, {"NEX_AUTO_SETUP_BROWSER": "0"}, clear=False),
        ]
        for patch in self._patches:
            patch.start()
        browser_engine._STATE.update(
            {"state": "idle", "detail": "", "launch_error": "", "started_at": 0.0, "finished_at": 0.0}
        )

    def tearDown(self):
        for patch in self._patches:
            patch.stop()
        self._tmp.cleanup()

    def test_no_browser_detected_on_a_bare_machine(self):
        self.assertFalse(browser_engine.browser_present())
        state = browser_engine.browser_state()
        self.assertFalse(state["available"])
        self.assertFalse(state["bundled_chromium"])

    def test_bundled_chromium_folder_counts_as_present(self):
        (Path(self._tmp.name) / "chromium-1255" / "chrome-linux").mkdir(parents=True)
        (Path(self._tmp.name) / "chromium-1255" / "chrome-linux" / "chrome").write_text("")
        self.assertTrue(browser_engine.browser_present())

    def test_launch_falls_back_to_installed_edge(self):
        browser, kind = asyncio.run(
            browser_engine.launch(_FakePlaywright("msedge"))
        )
        self.assertEqual(browser, "browser:msedge")
        self.assertEqual(kind, "Microsoft Edge")

    def test_launch_prefers_bundled_chromium(self):
        _, kind = asyncio.run(browser_engine.launch(_FakePlaywright("chromium")))
        self.assertEqual(kind, "chromium")

    def test_launch_raises_helpful_error_when_nothing_starts(self):
        with self.assertRaises(browser_engine.BrowserUnavailable) as ctx:
            asyncio.run(browser_engine.launch(_FakePlaywright("none")))
        message = ctx.exception.user_error()
        self.assertIn("No browser could be started", message)
        self.assertIn("Engines tab", message)
        # The failure is remembered so /api/platforms stops claiming "active".
        self.assertTrue(browser_engine.browser_state()["launch_error"])

    def test_error_result_shape_matches_api_contract(self):
        exc = browser_engine.BrowserUnavailable("boom", hint="do this")
        result = browser_engine.error_result(exc, "9876543210", "blinkit")
        self.assertEqual(result["status"], "ERROR")
        self.assertEqual(result["mobile"], "9876543210")
        self.assertEqual(result["service"], "blinkit")
        self.assertIn("boom", result["error"])
        self.assertIn("setup_hint", result)


class ReadinessTests(unittest.TestCase):
    def test_browser_platforms_are_active_when_a_browser_exists(self):
        from api import main

        with mock.patch.object(browser_engine, "browser_state", return_value={
            "available": True, "installing": False, "launch_error": "",
            "bundled_chromium": True, "system_chrome": False, "system_edge": False,
            "playwright_installed": True, "state": "ready", "detail": "",
        }):
            for key in ("swiggy", "zepto", "amazon", "ajio", "nykaa", "blinkit", "jiomart", "dominos"):
                self.assertEqual(main._platform_readiness(key)[0], "active", key)

    def test_browser_platforms_report_installing_during_download(self):
        from api import main

        with mock.patch.object(browser_engine, "browser_state", return_value={
            "available": False, "installing": True, "launch_error": "",
            "bundled_chromium": False, "system_chrome": False, "system_edge": False,
            "playwright_installed": True, "state": "installing", "detail": "",
        }):
            status, hint = main._platform_readiness("swiggy")
        self.assertEqual(status, "installing")
        self.assertIn("background", hint)

    def test_zomato_and_bigbasket_use_the_browser_fallback(self):
        from api import main

        with mock.patch.object(main, "_zomato_backend_configured", return_value=False), \
             mock.patch.object(main, "_bigbasket_session_available", return_value=False), \
             mock.patch.object(browser_engine, "browser_state", return_value={
                 "available": True, "installing": False, "launch_error": "",
                 "bundled_chromium": True, "system_chrome": True, "system_edge": False,
                 "playwright_installed": True, "state": "ready", "detail": "",
             }):
            self.assertEqual(main._platform_readiness("zomato")[0], "active")
            self.assertEqual(main._platform_readiness("bigbasket")[0], "active")



class TestSharedBrowserIdentity(unittest.TestCase):
    """One realistic desktop-Chrome identity shared by every engine."""

    def test_user_agent_is_a_current_desktop_chrome(self):
        from checkers import user_agent

        ua = user_agent.DESKTOP_USER_AGENT
        self.assertIn("Mozilla/5.0", ua)
        self.assertIn("Chrome/", ua)
        self.assertNotIn("Headless", ua)
        self.assertNotIn("bot", ua.lower())
        major = ua.split("Chrome/")[1].split(".")[0]
        self.assertTrue(major.isdigit())
        self.assertGreaterEqual(int(major), 120)

    def test_client_hints_match_the_user_agent_version(self):
        from checkers import user_agent

        major = user_agent.DESKTOP_USER_AGENT.split("Chrome/")[1].split(".")[0]
        self.assertIn(f'v="{major}"', user_agent.SEC_CH_UA)
        self.assertEqual(user_agent.SEC_HEADERS["sec-ch-ua"], user_agent.SEC_CH_UA)

    def test_browser_contexts_send_the_identity_and_client_hints(self):
        self.assertEqual(
            browser_engine._CONTEXT_DEFAULTS["user_agent"],
            browser_engine.DESKTOP_USER_AGENT,
        )
        headers = browser_engine._CONTEXT_DEFAULTS["extra_http_headers"]
        self.assertEqual(headers["sec-ch-ua"], browser_engine.SEC_HEADERS["sec-ch-ua"])
        self.assertIn("accept-language", headers)

    def test_http_checkers_use_the_shared_identity(self):
        import flipkart_check

        ua = browser_engine.DESKTOP_USER_AGENT
        self.assertEqual(flipkart_check.BASE_HEADERS["User-Agent"], ua)
        self.assertTrue(flipkart_check.BASE_HEADERS["X-User-Agent"].startswith(ua))
        self.assertIn("sec-ch-ua", flipkart_check.BASE_HEADERS)

    def test_user_agent_can_be_overridden_from_the_environment(self):
        with mock.patch.dict(os.environ, {"NEX_USER_AGENT": "MyAgent/1.0"}):
            import importlib

            from checkers import user_agent

            reloaded = importlib.reload(user_agent)
            try:
                self.assertEqual(reloaded.DESKTOP_USER_AGENT, "MyAgent/1.0")
            finally:
                os.environ.pop("NEX_USER_AGENT", None)
                importlib.reload(user_agent)


if __name__ == "__main__":
    unittest.main()
