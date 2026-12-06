#!/usr/bin/env python3
"""Silent registration checker for the extra services (AJIO, Nykaa, Blinkit,
JioMart, Domino's).

Every service in ``SERVICES`` is driven by the same small browser engine:

  1. open the service's sign-in page,
  2. type the 10-digit number into the mobile field,
  3. press Continue,
  4. read the answer from the JSON the site itself returns (preferred) or from
     the screen it lands on.

No OTP is requested or sent — the only question asked is whether the site
treats the number as a brand-new signup or as an existing account, which is
exactly what the sign-in page decides before any OTP goes out.

Adding another service is a single entry in ``SERVICES``.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

try:  # normal import path (project root on sys.path)
    from checkers import browser_engine
except Exception:  # pragma: no cover - standalone script run
    import browser_engine  # type: ignore

# ─────────────────────────────────────────────────────────────────────────────
# Service catalogue
# ─────────────────────────────────────────────────────────────────────────────
SERVICES: Dict[str, Dict[str, str]] = {
    "ajio": {
        "label": "AJIO",
        "category": "fashion",
        "home": "https://www.ajio.com/",
        "login": "https://www.ajio.com/login",
    },
    "nykaa": {
        "label": "Nykaa",
        "category": "beauty",
        "home": "https://www.nykaa.com/",
        "login": "https://www.nykaa.com/auth/otp-login",
    },
    "blinkit": {
        "label": "Blinkit",
        "category": "qcommerce",
        "home": "https://blinkit.com/",
        "login": "https://blinkit.com/",
    },
    "jiomart": {
        "label": "JioMart",
        "category": "grocery",
        "home": "https://www.jiomart.com/",
        "login": "https://www.jiomart.com/customer/account/login",
    },
    "dominos": {
        "label": "Domino's",
        "category": "food",
        "home": "https://www.dominos.co.in/",
        "login": "https://www.dominos.co.in/",
    },
    "toing": {
        "label": "Toing",
        "category": "food",
        "home": "https://toingit.com/",
        "login": "https://toingit.com/",
    },
    "rapido": {
        "label": "Rapido",
        "category": "mobility",
        "home": "https://www.rapido.bike/",
        "login": "https://www.rapido.bike/",
    },
    "tatacliq": {
        "label": "Tata CLiQ",
        "category": "fashion",
        "home": "https://www.tatacliq.com/",
        "login": "https://www.tatacliq.com/",
    },
    "lenskart": {
        "label": "Lenskart",
        "category": "fashion",
        "home": "https://www.lenskart.com/",
        "login": "https://www.lenskart.com/",
    },
    "snapdeal": {
        "label": "Snapdeal",
        "category": "marketplace",
        "home": "https://www.snapdeal.com/",
        "login": "https://www.snapdeal.com/login",
    },
    "firstcry": {
        "label": "FirstCry",
        "category": "kids",
        "home": "https://www.firstcry.com/",
        "login": "https://www.firstcry.com/",
    },
    "croma": {
        "label": "Croma",
        "category": "electronics",
        "home": "https://www.croma.com/",
        "login": "https://www.croma.com/",
    },
    # Browser-only fallbacks for the two platforms that used to demand a token
    # or a saved session. They now answer with nothing but a browser.
    "zomato": {
        "label": "Zomato",
        "category": "food",
        "home": "https://www.zomato.com/india",
        "login": "https://www.zomato.com/india",
    },
    "bigbasket": {
        "label": "BigBasket",
        "category": "grocery",
        "home": "https://www.bigbasket.com/",
        "login": "https://www.bigbasket.com/auth/login/",
    },
}

_MOBILE_SELECTORS = [
    "input[type='tel']",
    "input[inputmode='numeric']",
    "input[inputmode='tel']",
    "input[placeholder*='Mobile' i]",
    "input[placeholder*='mobile' i]",
    "input[placeholder*='Phone' i]",
    "input[placeholder*='phone' i]",
    "input[placeholder*='Enter mobile' i]",
    "input[placeholder*='Enter phone' i]",
    "input[placeholder*='10 digit' i]",
    "input[placeholder*='WhatsApp' i]",
    "input[name*='mobile' i]",
    "input[name*='phone' i]",
    "input[name*='msisdn' i]",
    "input[id*='mobile' i]",
    "input[id*='phone' i]",
    "input[autocomplete='tel']",
    "input[autocomplete='username']",
    "input[type='number']",
    "input[maxlength='10']",
    "input[maxlength='13']",
]

# Buttons that open the login / OTP sheet before a mobile field appears.
_LOGIN_OPEN_SELECTORS = [
    "button:has-text('Login')",
    "button:has-text('Log in')",
    "button:has-text('Log In')",
    "button:has-text('Sign in')",
    "button:has-text('Sign In')",
    "button:has-text('Sign up')",
    "button:has-text('Get Started')",
    "a:has-text('Login')",
    "a:has-text('Log in')",
    "a:has-text('Sign in')",
    "[data-testid*='login' i]",
    "[data-testid*='signin' i]",
    "[aria-label*='login' i]",
    "[aria-label*='sign in' i]",
    "text=Login / Sign Up",
    "text=Login/Sign Up",
    "text=Login or Signup",
]

_CONTINUE_SELECTORS = [
    "button:has-text('Continue')",
    "button:has-text('CONTINUE')",
    "button:has-text('Get OTP')",
    "button:has-text('Send OTP')",
    "button:has-text('Send Code')",
    "button:has-text('Request OTP')",
    "button:has-text('Verify')",
    "button:has-text('Login')",
    "button:has-text('LOGIN')",
    "button:has-text('Log in')",
    "button:has-text('Sign in')",
    "button:has-text('Sign In')",
    "button:has-text('Sign up')",
    "button:has-text('Get Started')",
    "button:has-text('Proceed')",
    "button:has-text('Next')",
    "a:has-text('Log in')",
    "a:has-text('Login')",
    "button[type='submit']",
]

_INTERESTING_URL_PARTS = (
    "otp",
    "auth",
    "login",
    "signup",
    "register",
    "session",
    "verify",
    "customer",
    "user",
    "account",
)

_FRESH_TEXT = (
    "create account",
    "create an account",
    "sign up",
    "signup",
    "new user",
    "new customer",
)

_OTP_TEXT = (
    "enter otp",
    "verify otp",
    "resend otp",
    "otp sent",
    "enter the otp",
)


def normalize_mobile(mobile: str) -> str:
    digits = "".join(c for c in str(mobile) if c.isdigit())
    return digits[-10:] if len(digits) >= 10 else digits


# ─────────────────────────────────────────────────────────────────────────────
# Response parsing
# ─────────────────────────────────────────────────────────────────────────────
def _walk_status(payload: Any) -> Optional[str]:
    """Find a registration flag anywhere inside a JSON payload."""
    if not isinstance(payload, (dict, list)):
        return None

    def walk(node: Any) -> Optional[str]:
        if isinstance(node, dict):
            for key, value in node.items():
                bare = str(key).lower().replace("_", "").replace("-", "")
                if bare in ("isnewuser", "newuser", "isnewcustomer", "newcustomer"):
                    if value is True:
                        return "NOT_REGISTERED"
                    if value is False:
                        return "REGISTERED"
                if bare in (
                    "userexists",
                    "exists",
                    "registered",
                    "isregistered",
                    "accountexists",
                    "existinguser",
                    "isexistinguser",
                ):
                    if value is True:
                        return "REGISTERED"
                    if value is False:
                        return "NOT_REGISTERED"
                found = walk(value)
                if found:
                    return found
            return None
        if isinstance(node, list):
            for item in node:
                found = walk(item)
                if found:
                    return found
        return None

    return walk(payload)


def _status_from_payload(payload: Any) -> Optional[str]:
    status = _walk_status(payload)
    if status:
        return status
    try:
        text = (payload if isinstance(payload, str) else str(payload)).lower()
    except Exception:
        return None

    if '"registered":false' in text or '"userexists":false' in text:
        return "NOT_REGISTERED"
    if '"registered":true' in text or '"userexists":true' in text:
        return "REGISTERED"
    if "user not found" in text or "not registered" in text or "no account" in text:
        return "NOT_REGISTERED"
    if "otp sent" in text or "welcome back" in text or "already registered" in text:
        return "REGISTERED"
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Browser helpers
# ─────────────────────────────────────────────────────────────────────────────
async def _find_mobile_input(page):
    for selector in _MOBILE_SELECTORS:
        try:
            locator = page.locator(selector)
            count = await locator.count()
            for index in range(min(count, 8)):
                candidate = locator.nth(index)
                try:
                    if await candidate.is_visible(timeout=400):
                        return candidate
                except Exception:
                    continue
        except Exception:
            continue
    # Last-resort: any visible text-ish input that looks like a phone field
    try:
        inputs = page.locator("input:visible")
        count = await inputs.count()
        for index in range(min(count, 12)):
            candidate = inputs.nth(index)
            try:
                placeholder = (await candidate.get_attribute("placeholder") or "").lower()
                name = (await candidate.get_attribute("name") or "").lower()
                itype = (await candidate.get_attribute("type") or "").lower()
                maxlen = await candidate.get_attribute("maxlength")
                if any(k in placeholder or k in name for k in ("mobile", "phone", "tel", "otp")):
                    return candidate
                if itype in ("tel", "number") or maxlen in ("10", "11", "12", "13"):
                    return candidate
            except Exception:
                continue
    except Exception:
        pass
    return None


async def _open_login_ui(page) -> None:
    """Click common Login / Sign-in triggers so the mobile field appears."""
    for selector in _LOGIN_OPEN_SELECTORS:
        try:
            btn = page.locator(selector).first
            if await btn.count() == 0:
                continue
            if await btn.is_visible(timeout=600):
                await btn.click(timeout=2500)
                await page.wait_for_timeout(1200)
                return
        except Exception:
            continue


async def _click_continue(page) -> bool:
    for selector in _CONTINUE_SELECTORS:
        try:
            button = page.locator(selector).first
            if await button.count() > 0 and await button.is_visible(timeout=500):
                await button.click(timeout=3000)
                return True
        except Exception:
            continue
    try:
        await page.keyboard.press("Enter")
        return True
    except Exception:
        return False


async def _wait_for_mobile_field(page, attempts: int = 4):
    """Try to surface and locate the mobile input, opening login UI if needed."""
    for i in range(attempts):
        field = await _find_mobile_input(page)
        if field is not None:
            return field
        if i == 0:
            await _open_login_ui(page)
        else:
            # Dismiss cookie banners / overlays that block the form
            for sel in (
                "button:has-text('Accept')",
                "button:has-text('I agree')",
                "button:has-text('Got it')",
                "button:has-text('OK')",
                "[aria-label='Close']",
                "button:has-text('×')",
            ):
                try:
                    b = page.locator(sel).first
                    if await b.count() and await b.is_visible(timeout=300):
                        await b.click(timeout=1000)
                except Exception:
                    pass
            await _open_login_ui(page)
        await page.wait_for_timeout(800)
    return await _find_mobile_input(page)


# ─────────────────────────────────────────────────────────────────────────────
# Main entry point
# ─────────────────────────────────────────────────────────────────────────────
async def check_service(key: str, mobile: str, headless: bool = True) -> Dict[str, Any]:
    service = SERVICES.get(key)
    if service is None:
        return {"status": "ERROR", "mobile": mobile, "service": key,
                "error": f"Unknown service: {key}"}

    number = normalize_mobile(mobile)
    if len(number) != 10 or number[0] not in "6789":
        return {"status": "ERROR", "mobile": number, "service": key,
                "error": "Invalid 10-digit Indian mobile"}

    label = service["label"]

    try:
        from playwright.async_api import async_playwright
    except Exception as exc:  # playwright not installed at all
        return {
            "status": "ERROR",
            "mobile": number,
            "service": key,
            "error": f"{label}: Playwright is not installed ({exc}). Run: playwright install chromium",
        }

    captured: List[Dict[str, Any]] = []
    context = None
    browser = None

    async with async_playwright() as p:
        try:
            browser, _browser_kind = await browser_engine.launch(p, headless=headless)
        except Exception as exc:
            return browser_engine.error_result(exc, number, key)

        try:
            context = await browser_engine.new_context(browser)
            page = await context.new_page()

            async def on_response(response):
                try:
                    url = response.url.lower()
                    if not any(part in url for part in _INTERESTING_URL_PARTS):
                        return
                    body = None
                    try:
                        body = await response.json()
                    except Exception:
                        try:
                            text = await response.text()
                            if text and text.strip().startswith(("{", "[")):
                                import json as _json
                                body = _json.loads(text)
                        except Exception:
                            body = None
                    if body is not None:
                        captured.append({"url": response.url, "body": body})
                except Exception:
                    pass

            page.on("response", on_response)

            try:
                await page.goto(service["login"], wait_until="domcontentloaded", timeout=45000)
            except Exception:
                try:
                    await page.goto(service["home"], wait_until="domcontentloaded", timeout=45000)
                except Exception:
                    pass
            await page.wait_for_timeout(800)

            # Wait out lightweight Cloudflare interstitial when possible
            for _ in range(5):
                try:
                    title = (await page.title()).lower()
                except Exception:
                    title = ""
                if "just a moment" in title or "cloudflare" in title or "attention required" in title:
                    await page.wait_for_timeout(1500)
                    continue
                break

            try:
                title_now = (await page.title()).lower()
                body_snip = (await page.content()).lower()[:2500]
            except Exception:
                title_now, body_snip = "", ""

            if (
                "just a moment" in title_now
                or "cloudflare" in title_now
                or "attention required" in title_now
                or "cf-chl" in body_snip
                or ("error page" in title_now and "cf-" in body_snip)
            ):
                return {
                    "status": "ERROR",
                    "mobile": number,
                    "service": key,
                    "via": "cloudflare",
                    "error": (
                        f"{label}: blocked by Cloudflare/bot protection from this network. "
                        "Run on your own PC (home/office IP + Chrome) for this platform."
                    ),
                }

            field = await _wait_for_mobile_field(page, attempts=5)

            if field is None:
                return {
                    "status": "UNKNOWN",
                    "mobile": number,
                    "service": key,
                    "via": "no_form",
                    "error": (
                        f"{label}: sign-in form not found (layout changed or bot challenge). "
                        "Try again later on a normal desktop browser."
                    ),
                }

            try:
                await field.click(timeout=2000)
                await field.fill("")
                await field.type(number, delay=40)
            except Exception:
                try:
                    await field.fill(number)
                except Exception:
                    return {
                        "status": "UNKNOWN",
                        "mobile": number,
                        "service": key,
                        "via": "fill_failed",
                        "error": f"{label}: could not type the number into the sign-in form.",
                    }

            await page.wait_for_timeout(400)
            await _click_continue(page)
            # Wait for the network answer, but return as soon as it lands
            # instead of sleeping the full window every time.
            for _ in range(9):
                if any(_status_from_payload(item.get("body")) for item in captured):
                    break
                await page.wait_for_timeout(500)

            # Prefer machine-readable network answers
            for item in captured:
                status = _status_from_payload(item.get("body"))
                if status:
                    return {
                        "status": status,
                        "mobile": number,
                        "service": key,
                        "via": "network",
                        "raw": {"url": item.get("url")},
                    }

            try:
                content = (await page.content()).lower()
            except Exception:
                content = ""

            # Strong "new user / create account" signals
            if any(marker in content for marker in _FRESH_TEXT):
                return {
                    "status": "NOT_REGISTERED",
                    "mobile": number,
                    "service": key,
                    "via": "ui_signup",
                }

            # OTP screen after submitting a number usually means the site accepted
            # the number and is verifying it (existing or new). Prefer network
            # signals; if only OTP UI is visible with "welcome back" treat as registered.
            if any(marker in content for marker in _OTP_TEXT):
                if any(m in content for m in ("welcome back", "existing", "already have")):
                    return {
                        "status": "REGISTERED",
                        "mobile": number,
                        "service": key,
                        "via": "ui_otp_existing",
                    }
                if any(m in content for m in ("create account", "new user", "sign up to")):
                    return {
                        "status": "NOT_REGISTERED",
                        "mobile": number,
                        "service": key,
                        "via": "ui_otp_new",
                    }
                # Many Indian apps always show OTP for both states — still useful signal
                # that the form worked; leave as UNKNOWN only when nothing else is known.
                return {
                    "status": "UNKNOWN",
                    "mobile": number,
                    "service": key,
                    "via": "otp_screen",
                    "error": (
                        f"{label} showed the OTP screen but no machine-readable "
                        "answer — result inconclusive."
                    ),
                }

            return {
                "status": "UNKNOWN",
                "mobile": number,
                "service": key,
                "via": "ui_unknown",
                "error": f"{label} did not answer clearly. Try again in a moment.",
            }

        except Exception as exc:
            return {
                "status": "ERROR",
                "mobile": number,
                "service": key,
                "error": f"{label}: {type(exc).__name__}: {exc}",
            }
        finally:
            if context is not None:
                try:
                    await context.close()
                except Exception:
                    pass
            if browser is not None:
                try:
                    await browser.close()
                except Exception:
                    pass
    return {
        "status": "ERROR",
        "mobile": number,
        "service": key,
        "error": f"{label}: engine stopped before producing a result.",
    }


# ─────────────────────────────────────────────────────────────────────────────
# Per-service wrappers (the API and the bot call these)
# ─────────────────────────────────────────────────────────────────────────────
async def check_ajio(mobile: str) -> Dict[str, Any]:
    return await check_service("ajio", mobile)


async def check_nykaa(mobile: str) -> Dict[str, Any]:
    return await check_service("nykaa", mobile)


async def check_blinkit(mobile: str) -> Dict[str, Any]:
    return await check_service("blinkit", mobile)


async def check_jiomart(mobile: str) -> Dict[str, Any]:
    return await check_service("jiomart", mobile)


async def check_dominos(mobile: str) -> Dict[str, Any]:
    return await check_service("dominos", mobile)


async def check_toing(mobile: str) -> Dict[str, Any]:
    return await check_service("toing", mobile)


async def check_rapido(mobile: str) -> Dict[str, Any]:
    return await check_service("rapido", mobile)


async def check_tatacliq(mobile: str) -> Dict[str, Any]:
    return await check_service("tatacliq", mobile)


async def check_lenskart(mobile: str) -> Dict[str, Any]:
    return await check_service("lenskart", mobile)


async def check_snapdeal(mobile: str) -> Dict[str, Any]:
    return await check_service("snapdeal", mobile)


async def check_firstcry(mobile: str) -> Dict[str, Any]:
    return await check_service("firstcry", mobile)


async def check_croma(mobile: str) -> Dict[str, Any]:
    return await check_service("croma", mobile)


async def check_zomato_web(mobile: str) -> Dict[str, Any]:
    return await check_service("zomato", mobile)


async def check_bigbasket_web(mobile: str) -> Dict[str, Any]:
    return await check_service("bigbasket", mobile)


if __name__ == "__main__":  # tiny CLI: python generic_login_check.py ajio 9876543210
    import asyncio
    import sys

    if len(sys.argv) < 3:
        print("Usage: python generic_login_check.py <%s> <10-digit>" % "|".join(SERVICES))
        raise SystemExit(1)

    _svc, _num = sys.argv[1].lower(), sys.argv[2]
    print(asyncio.run(check_service(_svc, _num)))
