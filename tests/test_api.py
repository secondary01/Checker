#!/usr/bin/env python3
"""Unit tests for NexChecker FastAPI backend endpoints."""

import os
import unittest
import unittest.mock
import sys
from pathlib import Path

os.environ["ENVIRONMENT"] = "testing"
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
CHECKERS_ROOT = ROOT / "checkers"
NEXBOT_ROOT = ROOT / "NexBot"
for p in (str(ROOT), str(CHECKERS_ROOT), str(NEXBOT_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from api.main import app

client = TestClient(app)


class TestNexCheckerAPI(unittest.TestCase):
    def test_health_check(self):
        resp = client.get("/api/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data.get("status"), "healthy")
        self.assertEqual(data.get("service"), "NexChecker")
        self.assertIn("engines", data)
        self.assertIn("meesho", data["engines"])

    def test_platforms_list(self):
        resp = client.get("/api/platforms")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("platforms", data)
        self.assertIn("active_count", data)
        keys = [p["key"] for p in data["platforms"]]
        self.assertIn("zomato", keys)
        self.assertIn("flipkart", keys)
        self.assertIn("bigbasket", keys)
        self.assertIn("meesho", keys)
        for p in data["platforms"]:
            self.assertNotIn("module", p)
            self.assertNotIn("mechanism", p)

    def test_invalid_phone_check(self):
        resp = client.post("/api/checker/phone", json={"target_phone": "123", "platform": "meesho"})
        self.assertEqual(resp.status_code, 400)

    def test_web_ui_serving(self):
        resp = client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/html", resp.headers.get("content-type", ""))
        self.assertIn("zomato", resp.text.lower())
        self.assertIn("/api-docs", resp.text)

    def test_api_docs_serving(self):
        for route in ("/api-docs", "/api-docs/"):
            resp = client.get(route)
            self.assertEqual(resp.status_code, 200)
            self.assertIn("text/html", resp.headers.get("content-type", ""))
            self.assertIn("NexChecker", resp.text)
            self.assertNotIn("/api/v1/purchase", resp.text)
            self.assertNotIn("Targeted Virtual Number Purchase", resp.text)
            self.assertIn("Checker Engines", resp.text)
            self.assertIn("Rules &amp; Notes", resp.text)
            self.assertIn("X-Test-Bypass", resp.text)
            self.assertIn("dynamicLogoImg", resp.text)
            self.assertIn("dynamicLogoImgStage", resp.text)
            self.assertIn('id="topNav"', resp.text)
            self.assertIn('id="menuToggle"', resp.text)
            self.assertIn("hamburger-box", resp.text)
            self.assertIn('aria-expanded="false"', resp.text)
            self.assertNotIn("Security Layer", resp.text)
            self.assertNotIn("api/auth.py", resp.text)
            self.assertNotIn("version-badge", resp.text)
            self.assertNotIn("Error Reference", resp.text)
            self.assertNotIn("Interactive API Playground", resp.text)
            self.assertNotIn("Active Services", resp.text)
            self.assertNotIn("copyBaseUrlBtn", resp.text)
            self.assertNotIn("liveHealthPill", resp.text)
            self.assertNotIn("heroServiceStack", resp.text)
            self.assertNotIn("Module &amp; Mechanism", resp.text)
            self.assertNotIn("X-API-Key", resp.text)

        css_resp = client.get("/static/api-docs.css")
        self.assertEqual(css_resp.status_code, 200)
        self.assertIn("color-scheme: dark", css_resp.text)
        self.assertIn(".line-num", css_resp.text)
        self.assertIn(".tok-key", css_resp.text)
        self.assertIn("#9cdcfe", css_resp.text)
        self.assertIn("#ce9178", css_resp.text)
        self.assertIn("tr-wipe-in", css_resp.text)
        self.assertIn("tr-dissolve-in", css_resp.text)
        self.assertIn("tr-crosscut-in", css_resp.text)
        self.assertIn("tr-spin-in", css_resp.text)
        self.assertIn("tr-cutaway-in", css_resp.text)
        self.assertIn(".top-nav", css_resp.text)
        self.assertIn(".hamburger-box", css_resp.text)
        self.assertIn(".menu-toggle.is-open", css_resp.text)
        self.assertIn("margin: 0 auto;", css_resp.text)
        js_resp = client.get("/static/api-docs.js")
        self.assertEqual(js_resp.status_code, 200)
        self.assertIn("highlightJSON", js_resp.text)
        self.assertIn("highlightCode", js_resp.text)
        self.assertIn("renderCodeLines", js_resp.text)
        self.assertIn("TRANSITIONS", js_resp.text)
        self.assertIn("el.cyclingServiceLabel.textContent = p.label;", js_resp.text)
        self.assertIn("aria-expanded", js_resp.text)
        self.assertIn("Escape", js_resp.text)
        self.assertIn("currentId = 'engines-matrix'", js_resp.text)
        self.assertNotIn("p.module", js_resp.text)
        self.assertNotIn("p.mechanism", js_resp.text)
        self.assertNotIn("YOUR_SERVER_API_KEY", js_resp.text)
        self.assertNotIn("YOUR_NEXNUM_KEY", js_resp.text)
        self.assertNotIn("&format=json", js_resp.text)
        self.assertNotIn("api_key=", js_resp.text)

    def test_bot_webhook_endpoint(self):
        # Empty or mock update payload
        resp = client.post("/bot/webhook", json={"update_id": 999999})
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json().get("ok"))

    def test_openapi_schema_visibility(self):
        docs_resp = client.get("/docs")
        self.assertEqual(docs_resp.status_code, 200)

        spec = client.get("/openapi.json").json()
        paths = set(spec.get("paths", {}).keys())
        expected_visible = {"/api/health", "/api/platforms", "/api-docs"}
        self.assertEqual(paths, expected_visible)
        self.assertEqual(set(spec["paths"]["/api-docs"].keys()), {"get"})
        self.assertEqual(client.head("/api-docs").status_code, 200)

        hidden_routes = (
            "/health",
            "/",
            "/checker",
            "/app",
            "/api/v1/purchase",
            "/api/auth/verify",
            "/api/auth/me",
            "/api/history",
            "/api/history/clear",
            "/api/history/{record_id}",
            "/api/admin/users",
            "/bot/webhook",
            "/api/bot/webhook",
            "/api/check/phone",
            "/api/checker/phone",
            "/api/check/batch",
            "/api/checker/batch",
        )
        for route in hidden_routes:
            self.assertNotIn(route, paths)


    def test_guest_site_access_allowed_by_default(self):
        """A plain browser visit (no Telegram payload) can use the site."""
        with unittest.mock.patch.dict(os.environ, {"ENVIRONMENT": "production", "ALLOW_GUEST_ACCESS": "true"}):
            resp = client.get("/api/history?limit=5", headers={"X-Guest-ID": "g_site_test"})
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json().get("success"))
        self.assertEqual(resp.json()["user"]["auth_type"], "guest")

    def test_guest_site_access_can_be_disabled(self):
        """ALLOW_GUEST_ACCESS=false keeps the API Telegram-only."""
        with unittest.mock.patch.dict(os.environ, {"ENVIRONMENT": "production", "ALLOW_GUEST_ACCESS": "false"}):
            resp = client.get("/api/history?limit=5", headers={"X-Guest-ID": "g_site_test"})
        self.assertEqual(resp.status_code, 401)

    def test_invalid_telegram_payload_still_rejected(self):
        """A present but bad Telegram signature must never fall back to guest."""
        with unittest.mock.patch.dict(os.environ, {"ENVIRONMENT": "production", "ALLOW_GUEST_ACCESS": "true"}):
            resp = client.get(
                "/api/history?limit=5",
                headers={"X-Guest-ID": "g_site_test", "X-Telegram-Init-Data": "auth_date=1&user=%7B%7D&hash=deadbeef"},
            )
        self.assertIn(resp.status_code, (401, 403))

    def test_checker_self_call_is_refused(self):
        """A ZOMATO_CHECKER_URL aimed back at NexChecker must not recurse."""
        with unittest.mock.patch.dict(os.environ, {"ENVIRONMENT": "production", "ALLOW_GUEST_ACCESS": "true"}):
            resp = client.post(
                "/api/checker/phone",
                json={"target_phone": "8797553470", "platform": "zomato"},
                headers={"X-Guest-ID": "g_site_test", "X-NexChecker-Internal-Check": "1"},
            )
        self.assertEqual(resp.status_code, 409)
        self.assertIn("ZOMATO_CHECKER_URL", resp.json()["detail"])

    def test_check_all_platforms_returns_every_engine(self):
        """POST /api/checker/all must answer for every registered engine at once."""
        async def fake_exec(platform, phone):
            if platform == "flipkart":
                return {"status": "NOT_REGISTERED", "registered": False, "fresh": True}
            return {"status": "ERROR", "error": "not configured"}

        with unittest.mock.patch("api.main._execute_check", side_effect=fake_exec), \
                unittest.mock.patch("api.main.history_manager.record_check", new=unittest.mock.AsyncMock()):
            resp = client.post(
                "/api/checker/all",
                json={"phone": "8797553470"},
                headers={"X-Guest-ID": "g_all_test"},
            )

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        # Every platform with a working checker must answer (amazon/swiggy have
        # no checker, so they appear in /api/platforms but not in check-all)
        platforms_resp = client.get("/api/platforms")
        listed = {p["key"] for p in platforms_resp.json()["platforms"]}
        self.assertTrue(set(data["platforms"]).issubset(listed))
        self.assertEqual(data["platforms"]["flipkart"]["status"], "NOT_REGISTERED")
        self.assertEqual(data["summary"]["fresh"], 1)
        self.assertEqual(data["summary"]["errors"], len(data["platforms"]) - 1)

if __name__ == "__main__":
    unittest.main()
