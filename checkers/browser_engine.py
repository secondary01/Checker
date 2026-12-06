#!/usr/bin/env python3
"""Shared browser launcher for every Playwright-based NexChecker engine.

Why this module exists
----------------------
An engine that needs a browser dies with ``Executable doesn't exist`` when
Playwright's own Chromium build was never downloaded — which is what makes
half of the platforms show "Unavailable" on a fresh install.

This launcher removes that trap. For every check it tries, in order:

  1. Playwright's bundled Chromium (fastest, already there when installed),
  2. Google Chrome already installed on the machine (``channel="chrome"``),
  3. Microsoft Edge already installed on the machine (``channel="msedge"``),
  4. if none of them exist at all: download Playwright's Chromium once
     (``python -m playwright install chromium``) and try again.

So on a normal Windows/macOS machine the check just works — no terminal, no
manual download, because Chrome is already installed. On a bare server the
engine downloads its own browser the first time and caches it.

Engines call::

    from checkers.browser_engine import launch, BrowserUnavailable
    browser, kind = await launch(p)
"""

from __future__ import annotations

import asyncio
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ─────────────────────────────────────────────────────────────────────────────
# Launch configuration
# ─────────────────────────────────────────────────────────────────────────────
try:  # shared browser identity (see checkers/user_agent.py)
    from checkers.user_agent import (
        ACCEPT_LANGUAGE,
        DESKTOP_USER_AGENT,
        SEC_HEADERS,
    )
except Exception:  # pragma: no cover - standalone script run
    from user_agent import (  # type: ignore
        ACCEPT_LANGUAGE,
        DESKTOP_USER_AGENT,
        SEC_HEADERS,
    )

_EXTRA_HTTP_HEADERS = {
    **SEC_HEADERS,
    "accept-language": ACCEPT_LANGUAGE,
}

LAUNCH_ARGS = [
    "--disable-blink-features=AutomationControlled",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-notifications",
    "--disable-popup-blocking",
]

_CONTEXT_DEFAULTS: Dict[str, Any] = {
    "user_agent": DESKTOP_USER_AGENT,
    "extra_http_headers": _EXTRA_HTTP_HEADERS,
    "viewport": {"width": 1366, "height": 800},
    "locale": "en-IN",
    "timezone_id": "Asia/Kolkata",
}

_STEALTH_SCRIPT = (
    "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
    "Object.defineProperty(navigator, 'languages', {get: () => ['en-IN', 'en-GB', 'en']});"
    "Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});"
    "Object.defineProperty(navigator, 'hardwareConcurrency', {get: () => 8});"
    "Object.defineProperty(navigator, 'deviceMemory', {get: () => 8});"
    "window.chrome = window.chrome || {runtime: {}};"
)

# Set to "0" to forbid the automatic browser download.
AUTO_INSTALL_ENV = "NEX_AUTO_SETUP_BROWSER"

# Optional HTTP(S)/SOCKS proxy for all browser engines.
# Examples:
#   PROXY=http://user:pass@host:8080
#   PROXY=socks5://127.0.0.1:1080
#   PLAYWRIGHT_PROXY=http://host:3128
PROXY_ENV_KEYS = ("PLAYWRIGHT_PROXY", "PROXY", "NEX_PROXY", "HTTPS_PROXY", "HTTP_PROXY")


def get_proxy_config() -> Optional[Dict[str, str]]:
    """Return Playwright proxy dict from env, or None."""
    raw = ""
    for key in PROXY_ENV_KEYS:
        raw = (os.getenv(key) or "").strip()
        if raw:
            break
    if not raw:
        return None
    # Playwright accepts {"server": "http://host:port", "username": "...", "password": "..."}
    # or a single server URL that already embeds user:pass.
    cfg: Dict[str, str] = {"server": raw}
    # If URL is http://user:pass@host:port, Playwright still accepts it as server.
    return cfg

# Live install/launch state, read by /api/engines/status and the web UI.
_STATE: Dict[str, Any] = {
    "state": "idle",          # idle | installing | ready | failed
    "detail": "",
    "started_at": 0.0,
    "finished_at": 0.0,
    "launch_error": "",
}
_STATE_LOCK = threading.Lock()

_INSTALL_LOCK = threading.Lock()
_INSTALL_RUNNING = False
_INSTALL_FINISHED = False


class BrowserUnavailable(RuntimeError):
    """Raised when no browser could be started for a check."""

    def __init__(self, message: str, hint: str = "", errors: Optional[List[str]] = None):
        super().__init__(message)
        self.message = message
        self.hint = hint
        self.errors = errors or []

    def user_error(self) -> str:
        text = self.message
        if self.hint and self.hint not in text:
            text = f"{text} ({self.hint})"
        return text


# ─────────────────────────────────────────────────────────────────────────────
# Detection helpers (cheap file checks only — safe on the event loop)
# ─────────────────────────────────────────────────────────────────────────────
def _playwright_package_installed() -> bool:
    try:
        import playwright  # noqa: F401

        return True
    except Exception:
        return False


def _browser_roots() -> List[Path]:
    roots: List[Path] = []
    env = os.getenv("PLAYWRIGHT_BROWSERS_PATH", "").strip()
    if env:
        roots.append(Path(env))
    roots.append(Path.home() / ".cache" / "ms-playwright")
    roots.append(Path("/ms-playwright"))
    roots.append(Path(os.getenv("LOCALAPPDATA", "")) / "ms-playwright")
    seen: List[Path] = []
    for root in roots:
        if str(root) not in ("", ".") and root not in seen:
            seen.append(root)
    return seen


def _bundled_chromium_installed() -> bool:
    """True when Playwright's own Chromium/headless-shell build is on disk."""
    for root in _browser_roots():
        try:
            if not root.is_dir():
                continue
            for child in root.iterdir():
                name = child.name.lower()
                if name.startswith("chromium"):
                    binary = child / "chrome-linux" / "chrome"
                    if binary.is_file() or (child / "chrome-linux64" / "chrome").is_file():
                        return True
                    if name.startswith("chromium_headless_shell"):
                        return True
                    # macOS / Windows layouts
                    if (child / "chrome-mac").exists() or (child / "chrome-win").exists():
                        return True
                    if any(child.glob("**/chrome.exe")):
                        return True
                    return True
        except Exception:
            continue
    return False


def _system_browser_paths() -> Dict[str, List[str]]:
    """Well-known install locations for Chrome and Edge on each OS."""
    local = os.getenv("LOCALAPPDATA", "")
    program_files = os.getenv("PROGRAMFILES", "")
    program_files_x86 = os.getenv("PROGRAMFILES(X86)", "")
    return {
        "chrome": [
            "/opt/google/chrome/chrome",
            "/usr/bin/google-chrome",
            "/usr/bin/google-chrome-stable",
            "/usr/bin/chromium",
            "/usr/bin/chromium-browser",
            "/snap/bin/chromium",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            os.path.join(program_files, "Google", "Chrome", "Application", "chrome.exe"),
            os.path.join(program_files_x86, "Google", "Chrome", "Application", "chrome.exe"),
            os.path.join(local, "Google", "Chrome", "Application", "chrome.exe"),
        ],
        "msedge": [
            "/opt/microsoft/msedge/msedge",
            "/usr/bin/microsoft-edge",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            os.path.join(program_files, "Microsoft", "Edge", "Application", "msedge.exe"),
            os.path.join(program_files_x86, "Microsoft", "Edge", "Application", "msedge.exe"),
        ],
    }


def _system_browser(name: str) -> Optional[str]:
    for candidate in _system_browser_paths().get(name, []):
        if candidate and Path(candidate).is_file():
            return candidate
    return None


def system_chrome_path() -> Optional[str]:
    return _system_browser("chrome")


def system_edge_path() -> Optional[str]:
    return _system_browser("msedge")


def browser_present() -> bool:
    """True when *some* usable browser exists (bundled, Chrome, Edge, chromium)."""
    return bool(_bundled_chromium_installed() or system_chrome_path() or system_edge_path())


def browser_state() -> Dict[str, Any]:
    """Small JSON-safe snapshot used by /api/engines/status and readiness checks."""
    with _STATE_LOCK:
        state = dict(_STATE)
    state.update(
        {
            "playwright_installed": _playwright_package_installed(),
            "bundled_chromium": _bundled_chromium_installed(),
            "system_chrome": bool(system_chrome_path()),
            "system_edge": bool(system_edge_path()),
            "installing": state["state"] == "installing",
            "probe": probe_state(),
        }
    )
    state["available"] = bool(
        state["bundled_chromium"] or state["system_chrome"] or state["system_edge"]
    )
    return state


def record_launch_failure(message: str) -> None:
    with _STATE_LOCK:
        _STATE["launch_error"] = str(message or "")[:600]


def record_launch_success(kind: str = "") -> None:
    with _STATE_LOCK:
        _STATE["launch_error"] = ""
        if _STATE["state"] in ("idle", "failed"):
            _STATE["state"] = "ready"
            _STATE["detail"] = f"Browser ready ({kind or 'chromium'})" if kind else "Browser ready"


def is_termux() -> bool:
    """True when running inside Termux/Android (no desktop browser engine)."""
    if "com.termux" in os.getenv("PREFIX", ""):
        return True
    return "android" in sys.platform.lower()


def setup_hint() -> str:
    """One sentence explaining what to do when no browser can start."""
    if is_termux():
        return (
            "Browser engines cannot run on Termux/Android. Flipkart, Meesho and "
            "Myntra work here; run the browser platforms on a Windows/macOS/Linux PC."
        )
    state = browser_state()
    if _playwright_package_installed() and state["bundled_chromium"] and state["launch_error"]:
        return (
            "Browser is downloaded but cannot start on this machine. On Linux run "
            "'playwright install-deps chromium'; on Windows/macOS reinstall Chrome."
        )
    if not _playwright_package_installed():
        return "Playwright is not installed. Run: pip install playwright"
    if state["state"] == "installing":
        return "Browser engine is downloading now — this runs once, then checks start working."
    return (
        "Open the Engines tab and tap 'Set up browser engine' — NexChecker uses your "
        "installed Chrome/Edge, or downloads its own browser once."
    )


# ─────────────────────────────────────────────────────────────────────────────
# Self-install of Playwright's Chromium
# ─────────────────────────────────────────────────────────────────────────────
def _run_install(timeout: int = 600) -> Tuple[bool, str]:
    """Blocking: ``python -m playwright install chromium`` (+ deps when root)."""
    with _STATE_LOCK:
        _STATE.update(
            {
                "state": "installing",
                "detail": "Downloading browser engine…",
                "started_at": time.time(),
                "finished_at": 0.0,
            }
        )
    logs: List[str] = []
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "playwright", "install", "chromium"],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        logs.append((proc.stdout or "") + (proc.stderr or ""))
        if proc.returncode != 0 and os.name != "nt":
            # Missing Linux libs are not fatal for Windows/macOS users.
            try:
                deps = subprocess.run(
                    [sys.executable, "-m", "playwright", "install-deps", "chromium"],
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                )
                logs.append((deps.stdout or "") + (deps.stderr or ""))
            except Exception as exc:  # pragma: no cover - environment specific
                logs.append(f"install-deps skipped: {exc}")
    except Exception as exc:
        with _STATE_LOCK:
            _STATE.update(
                {
                    "state": "failed",
                    "detail": f"Browser download failed: {exc}",
                    "finished_at": time.time(),
                }
            )
        return False, str(logs[-1] if logs else exc)

    ok = _bundled_chromium_installed()
    with _STATE_LOCK:
        _STATE.update(
            {
                "state": "ready" if ok else "failed",
                "detail": (
                    "Browser engine is ready"
                    if ok
                    else "Browser download finished but no browser was found"
                ),
                "finished_at": time.time(),
            }
        )
    return ok, (logs[-1][-400:] if logs and not ok else "")


def ensure_browser(timeout: int = 600) -> bool:
    """Blocking install with a process-wide guard. Returns True when ready."""
    global _INSTALL_RUNNING, _INSTALL_FINISHED
    if is_termux():
        # Playwright's Chromium has no Termux/Android build — never try.
        with _STATE_LOCK:
            _STATE.update(
                {
                    "state": "failed",
                    "detail": "Browser engines are not available on Termux/Android",
                }
            )
        return False
    if browser_present():
        with _STATE_LOCK:
            if _STATE["state"] != "installing":
                _STATE["state"] = "ready"
                _STATE["detail"] = "Browser engine is ready"
        return True
    if not _playwright_package_installed():
        with _STATE_LOCK:
            _STATE.update(
                {
                    "state": "failed",
                    "detail": "Playwright is not installed — run: pip install playwright",
                }
            )
        return False
    with _INSTALL_LOCK:
        if _INSTALL_RUNNING:
            return browser_present()
        _INSTALL_RUNNING = True
    try:
        ok, _ = _run_install(timeout=timeout)
        _INSTALL_FINISHED = True
        return ok
    finally:
        _INSTALL_RUNNING = False


async def ensure_browser_async(timeout: int = 600) -> bool:
    """Same as :func:`ensure_browser` but does not block the event loop."""
    return await asyncio.to_thread(ensure_browser, timeout)


def start_background_install(timeout: int = 600) -> Dict[str, Any]:
    """Kick off the download in a daemon thread (used by startup and the UI)."""
    global _INSTALL_RUNNING
    with _INSTALL_LOCK:
        already = _INSTALL_RUNNING
        _INSTALL_RUNNING = True
    if not already:
        def _worker() -> None:
            global _INSTALL_RUNNING
            try:
                if not browser_present():
                    _run_install(timeout=timeout)
                else:
                    with _STATE_LOCK:
                        _STATE["state"] = "ready"
                        _STATE["detail"] = "Browser engine is ready"
            finally:
                _INSTALL_RUNNING = False

        threading.Thread(target=_worker, name="nex-browser-install", daemon=True).start()
    return browser_state()


def auto_install_allowed() -> bool:
    if is_termux():
        return False
    return os.getenv(AUTO_INSTALL_ENV, "1").strip().lower() not in ("0", "false", "no", "off")


# ─────────────────────────────────────────────────────────────────────────────
# Real launch probe
# ─────────────────────────────────────────────────────────────────────────────
_PROBE: Dict[str, Any] = {"done": False, "ok": False, "checked_at": 0.0}
_PROBE_LOCK = threading.Lock()


def probe_state() -> Dict[str, Any]:
    with _PROBE_LOCK:
        return dict(_PROBE)


async def probe_browser() -> bool:
    """Start (and close) a browser once to learn whether it really works.

    A downloaded build can still fail to start when system libraries are
    missing, so the Engines tab must not promise "active" on file presence
    alone. Never triggers a download.
    """
    try:
        from playwright.async_api import async_playwright
    except Exception as exc:
        record_launch_failure(f"playwright import failed: {exc}")
        with _PROBE_LOCK:
            _PROBE.update({"done": True, "ok": False, "checked_at": time.time()})
        return False

    ok = False
    try:
        async with async_playwright() as p:
            browser, _kind = await launch(p, allow_install=False)
            try:
                await browser.close()
            except Exception:
                pass
            ok = True
    except Exception as exc:
        record_launch_failure(str(exc)[:600])
        ok = False

    with _PROBE_LOCK:
        _PROBE.update({"done": True, "ok": ok, "checked_at": time.time()})
    with _STATE_LOCK:
        _STATE["probe_ok"] = ok
    return ok


def start_probe() -> None:
    """Run :func:`probe_browser` once, off the event loop."""
    if probe_state()["done"]:
        return

    def _worker() -> None:
        try:
            asyncio.run(probe_browser())
        except Exception:
            pass

    threading.Thread(target=_worker, name="nex-browser-probe", daemon=True).start()


# ─────────────────────────────────────────────────────────────────────────────
# Launch
# ─────────────────────────────────────────────────────────────────────────────
def _looks_like_missing_browser(error: BaseException) -> bool:
    text = f"{type(error).__name__}: {error}".lower()
    return any(
        marker in text
        for marker in (
            "executable doesn't exist",
            "executable doesn\u2019t exist",
            "distribution 'chrome' is not found",
            "distribution 'msedge' is not found",
            "distribution \"chrome\" is not found",
            "download new browsers",
            "playwright install",
        )
    )


async def launch(
    playwright,
    headless: bool = True,
    args: Optional[List[str]] = None,
    allow_install: bool = True,
    proxy: Optional[Dict[str, str]] = None,
) -> Tuple[Any, str]:
    """Start the best available browser and return ``(browser, kind)``.

    Raises :class:`BrowserUnavailable` when nothing can start.
    Proxy is taken from ``proxy`` arg or env (PROXY / PLAYWRIGHT_PROXY / NEX_PROXY).
    """
    launch_args = list(args if args is not None else LAUNCH_ARGS)
    errors: List[str] = []
    missing_browser = False
    proxy_cfg = proxy if proxy is not None else get_proxy_config()

    attempts: List[Tuple[str, Dict[str, Any]]] = [("chromium", {})]
    if system_chrome_path():
        attempts.append(("Google Chrome", {"channel": "chrome"}))
    if system_edge_path():
        attempts.append(("Microsoft Edge", {"channel": "msedge"}))
    # Even without a detected path, Chrome/Edge channels are cheap to try: the
    # detection list can miss exotic install dirs, the channel lookup cannot.
    if not system_chrome_path():
        attempts.append(("Google Chrome", {"channel": "chrome"}))
    if not system_edge_path():
        attempts.append(("Microsoft Edge", {"channel": "msedge"}))

    for kind, extra in attempts:
        try:
            kwargs = dict(extra)
            if proxy_cfg:
                kwargs["proxy"] = proxy_cfg
            browser = await playwright.chromium.launch(
                headless=headless, args=launch_args, **kwargs
            )
            record_launch_success(kind + ("+proxy" if proxy_cfg else ""))
            return browser, kind
        except Exception as exc:  # keep trying the next option
            errors.append(f"{kind}: {type(exc).__name__}: {str(exc)[:220]}")
            if _looks_like_missing_browser(exc):
                missing_browser = True

    install_running = _STATE.get("state") == "installing"
    if install_running:
        record_launch_failure("installing")
        raise BrowserUnavailable(
            "Browser engine is still downloading — try again in a minute",
            hint=setup_hint(),
            errors=errors,
        )

    if allow_install and auto_install_allowed() and (missing_browser or not browser_present()):
        ok = await ensure_browser_async()
        if ok:
            try:
                kwargs = {}
                if proxy_cfg:
                    kwargs["proxy"] = proxy_cfg
                browser = await playwright.chromium.launch(
                    headless=headless, args=launch_args, **kwargs
                )
                record_launch_success("downloaded chromium" + ("+proxy" if proxy_cfg else ""))
                return browser, "downloaded chromium"
            except Exception as exc:
                errors.append(f"downloaded chromium: {type(exc).__name__}: {str(exc)[:220]}")

    detail = " | ".join(errors[-3:]) or "no browser could be started"
    record_launch_failure(detail)
    raise BrowserUnavailable(
        "No browser could be started for this engine",
        hint=setup_hint(),
        errors=errors,
    )


async def new_context(browser, **overrides: Any):
    """Create a realistic desktop context with light anti-detection patches."""
    options = dict(_CONTEXT_DEFAULTS)
    # Proxy can also be set per-context; prefer explicit override, else env.
    if "proxy" not in overrides:
        proxy_cfg = get_proxy_config()
        if proxy_cfg:
            options["proxy"] = proxy_cfg
    options.update(overrides)
    context = await browser.new_context(**options)
    try:
        await context.add_init_script(_STEALTH_SCRIPT)
    except Exception:
        pass
    # Speed: block heavy binary assets (images / fonts / media). On shopping
    # login pages these are the bulk of the bytes and they crawl through a
    # slow proxy. The sign-in form is HTML/JS only, so blocking them makes
    # the page usable much faster without changing what we can detect.
    # Every browser checker goes through new_context, so this helps all of them.
    try:
        async def _block_heavy(route):
            try:
                if route.request.resource_type in ("image", "font", "media"):
                    await route.abort()
                else:
                    await route.continue_()
            except Exception:
                try:
                    await route.continue_()
                except Exception:
                    pass

        await context.route("**/*", _block_heavy)
    except Exception:
        pass
    return context


def error_result(exc: BaseException, mobile: str, service: str = "") -> Dict[str, Any]:
    """Uniform engine error dict for the API/bot, with an actionable hint."""
    if isinstance(exc, BrowserUnavailable):
        message = exc.user_error()
    else:
        message = f"{type(exc).__name__}: {str(exc)[:300]}"
    result: Dict[str, Any] = {"status": "ERROR", "mobile": mobile, "error": message}
    if service:
        result["service"] = service
    hint = setup_hint()
    if hint:
        result["setup_hint"] = hint
    return result


if __name__ == "__main__":  # quick diagnostics: python checkers/browser_engine.py
    import json

    print(json.dumps(browser_state(), indent=2))
    if not browser_present():
        print("No browser found — downloading Playwright Chromium…")
        print("ready:", ensure_browser())
        print(json.dumps(browser_state(), indent=2))
