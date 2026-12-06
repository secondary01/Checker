# Changes in this copy

## New "Aurora Glass" interface

The web app has been reskinned end to end — same features and IDs, a much better
feel:

- **Deep-space aurora background** with slow-drifting colour fields, frosted glass
  cards and a subtle grain layer. Every brand still repaints the whole UI in its own
  colour, exactly as before.
- **Light + dark themes.** New sun/moon switch in the header, remembered per device,
  and the browser chrome colour follows the theme. Dark is the default look.
- **Floating dock navigation** — the bottom bar is now a rounded, blurred dock with a
  gradient pill on the active tab.
- **Reworked hero, input and buttons**: bigger number field with a brand-coloured
  focus glow, gradient CTA with a light sweep, gradient-bordered "check all
  platforms" button, and glass tiles for the credential-free metrics strip.
- **Result card** with brand-tinted glow, tile-based meta grid, pill-shaped status
  badge, and matching styling for the check-all table, batch rows, history entries
  and engine cards (amber tint for platforms that still need the browser engine).
- **Motion**: gentle rise-in for tabs and result cards, hover lift on every card and
  chip — all disabled automatically under `prefers-reduced-motion`.

Files: new `web/skin.css` (design layer) and `web/theme.js` (theme switch);
`web/index.html` only gained the two includes and the theme button.

## One realistic browser identity everywhere (User-Agent + client hints)

Every request now looks like it came from a normal, current desktop Chrome, so a
platform cannot tell NexChecker apart from a person who opened the site in their
own browser.

- **New `checkers/user_agent.py`** — a single source of truth: the User-Agent
  (Chrome 141 on Windows 11), the matching `Sec-CH-UA` client hints, language
  headers, and helpers `browser_headers()` / `apply()`. Override it any time with
  the `NEX_USER_AGENT` environment variable.
- **Browser engines** get that identity *and* the matching client hints on every
  context, plus a slightly deeper stealth patch (languages, plugins,
  `hardwareConcurrency`, `deviceMemory`, `window.chrome`). Before this, Playwright
  sent Chrome 131 while its client hints announced the real version — a mismatch
  that many WAFs treat as a bot.
- **HTTP checkers** (Flipkart, BigBasket) now build their headers from the same
  identity instead of their own old copies.
- **Bot clients** (Meesho, Myntra, NexNum) no longer announce themselves as a bot:
  the old `Chrome/154` / `Chrome/156` (versions that do not exist) and
  `NexChecker-Bot/2.0` values are replaced with the shared desktop Chrome.

## "Unavailable" platforms fixed — one browser engine, zero manual setup

The ten platforms that showed **Unavailable** were not broken: they need a real
browser, and Playwright's own Chromium was simply never downloaded. Two fixes:

- **New `checkers/browser_engine.py`** — one launcher shared by Amazon, Swiggy,
  Zepto, AJIO, Nykaa, Blinkit, JioMart, Domino's, Zomato and BigBasket. It tries
  Playwright Chromium → **your installed Google Chrome** → **your installed Edge**
  → then downloads Chromium once and retries. On a normal Windows/macOS machine
  Chrome already exists, so the checks work with no terminal command at all.
- **Zomato and BigBasket no longer need a token or a saved session.** The configured
  engine is still used first (it is faster); the browser engine answers otherwise.
- **Self-healing setup** — at startup, if no browser is found, NexChecker downloads
  one in the background. The Engines tab gained a **Set up browser engine** button
  with live progress, and `GET /api/engines/status` exposes the same state.
- **Honest statuses** — a real launch probe runs at startup, so a browser that is
  downloaded but cannot start (missing Linux libraries) says exactly that instead
  of pretending to be active. Errors now fail in under a second with a plain-English
  hint instead of a stack-trace-ish message.


## "Check all platforms at once" + live dashboard

- **One-tap full scan.** `POST /api/checker/all` runs every live engine in parallel
  with a per-platform timeout, so a slow or unconfigured platform can never delay the
  rest. The Home screen has a new button under the main CTA and renders a row-by-row
  result table (logo, verdict, latency, setup hint) with a *Copy summary* button.
  Tapping a row jumps to that platform's single checker.
- **Live stats strip** on Home: total checks (animated count-up), live engines
  (`5/8`) and average response time, refreshed from `/api/health` every 30 seconds.
- **Batch scan** now marks failures as `⚠ Error` instead of a false "Registered".
- **Quick start guide** (`QUICKSTART.md`) written for non-developers: install, settings,
  start commands, what works out of the box, and troubleshooting.
- The zip is now packaged inside a single `NexChecker/` folder for a clean unpack.

## All 8 platforms out in the open — site **and** bot

- **Every platform is now visible and callable.** BigBasket and Zepto were commented
  out of the website and hard-coded to `DISABLED` on the server; both now run their real
  engines. The bot registry went from 3 platforms (Myntra, Flipkart, Zomato) to all 8,
  so `/bigbasket`, `/meesho`, `/amazon`, `/swiggy` and `/zepto` work in Telegram too.
- **New Engines tab** in the bottom navigation (Home · Batch · History · Engines). It
  lists every platform with its live state and, when something is not configured, the
  exact one-line command or file it needs.
- **Hidden result fields are back:** Platform and Status now show on the result card, and
  the Paste / Clear helpers are visible next to the number field.
- **Server reports why a platform is not ready.** `/api/platforms` returns
  `status: active | needs_setup` plus a `setup_hint`; the UI shows an amber dot on chips
  and an "engines need one-time setup" panel instead of silently failing.
- **Smart default brand.** If Zomato has no token/service configured, the site opens on
  the first platform that can answer instead of starting on a check that must fail.
- **Myntra works without a browser.** Its upstream API answers
  `{"registered": false}` with no `fresh` flag, which the client treated as
  "inconclusive" and then fell back to Playwright. That shape is now read as a fresh
  number, so Myntra returns instantly over HTTP.
- **Meesho retries once** when the upstream service answers `timeout` on the first try.
- **Clear browser error.** When Playwright is installed but its browser is not, checks
  now say `browser engine could not start on this server. Run: playwright install chromium`
  instead of an internal `TargetClosedError`.
- **Batch scan no longer marks failures as "Registered".** ERROR / UNKNOWN / CHALLENGE
  rows show `⚠ Error` and export as `Error` instead of a false verdict.
- **Gate message fixed:** the lock screen paragraph had no element id, so the
  "Telegram-only" explanation could never be replaced at runtime.

### What each platform needs

| Platform | Works out of the box | Setup if not |
|---|---|---|
| Flipkart | yes (plain HTTP) | — |
| Meesho | yes (upstream API) | — |
| Myntra | yes (upstream API) | — |
| Zomato | no | `ZOMATO_CHECKER_URL` → NexZomato service, or a token in `zomato_accounts/` |
| BigBasket | no | `python bb_save_state.py` once (saves `sessions/bb_state.json`) |
| Amazon / Swiggy / Zepto | needs a browser | `playwright install chromium` |

## Feature: run as a website **and** a bot

- The web app no longer requires Telegram to open. Inside Telegram the signed
  `initData` payload is still verified cryptographically; in a normal browser the page
  now starts an anonymous **guest session**, so checks, batch scanning and history all
  work on the plain site.
- Added `ALLOW_GUEST_ACCESS` (default `true`). Set it to `false` to keep the site
  Telegram-only; the bot is unaffected either way.
- Guest history is partitioned per browser via `X-Guest-ID`. A Telegram session that is
  present but invalid, tampered or expired is still rejected — it never downgrades to a
  guest session.
- Frontend shows `Guest mode` instead of a Telegram username in the header, and shows
  the "Open on Telegram" gate with an explanatory message if guest access is disabled
  server-side.
- API error messages now surface the server's `message` instead of `[object Object]`.
- README documents both entry points and the new setting.

## Fixed: checks hung and the whole site stopped answering

- **The Zomato engine was calling NexChecker's own API in an endless loop.** Its
  `ZOMATO_CHECKER_URL` default (`http://127.0.0.1:3000/api/checker/phone`) is the same
  route NexChecker itself serves, so every Zomato check re-entered the check endpoint,
  spawned another check, and so on. Each round blocked a worker thread until the
  recursion consumed the whole thread pool — after that every page and every other
  platform's check just hung until restart.
- Checks now send an `X-NexChecker-Internal-Check` marker and the check endpoints refuse
  such a self-call with `409`, so the engine falls straight through to its account-token
  fallback (or reports a clear "Zomato needs the NexZomato service or a token" error)
  instead of recursing. Regression test added (`test_checker_self_call_is_refused`).
- When no Zomato backend is configured the error message now says what is missing
  instead of a bare "service offline".
- `.env.example` documents that `ZOMATO_CHECKER_URL` must point at the separate
  NexZomato service (and `host.docker.internal` inside Docker), never at NexChecker.

## Fixes applied

This copy of NexChecker contains the following bug fixes.

## API (`api/`)

- **Telegram webhook returned HTTP 500 for every update** when the bot could not be
  initialised inside the API process (missing/invalid `BOT_TOKEN`, or the bot runs in
  its own container). Telegram retries non-200 responses forever, so the update queue
  backed up and bot buttons stopped working. The endpoint now returns
  `{"ok": true, "processed": false, "reason": "bot_unavailable"}` instead of 500.
- **Health/dashboard stats started with fake numbers** (42 checks, 18 registered, 24
  fresh, per-platform counts). They now start at 0.
- **Deleting a history record always reported success**, even when the record did not
  exist. It now returns whether anything was actually removed.

## Checker engines (`checkers/`)

- `checkers/__init__.py` imported every engine eagerly, so a single missing optional
  dependency (for example Playwright) made the whole package fail to import. Because
  `api/main.py` imports `checkers.zomato_check`, that import failure silently disabled
  **every** platform engine and every check returned "engine unavailable". Each engine
  is now imported independently; only the engine that needs the missing package is
  disabled.

## Bot (`NexBot/`)

- **Late-OTP path crashed**: the auto-cancel handler called `_persist_otp()` without the
  `order_id` argument. When an SMS arrived after the 10-minute auto-cancel, the OTP was
  never saved and the notification was never sent. Fixed the call.
- **"Buy Next" did not stop the previous SMS poller**: it called
  `stop_sms_poller(user_id)` while pollers are keyed by `order_id`, so the old poller
  kept running (stale card edits / duplicate OTP messages). It now stops the order
  being replaced.
- **"Refresh Sms" could update the wrong order**: it wrote the OTP without passing the
  order id, so with more than one platform in use the update could land on another
  order. It now targets the correct order.
- **`stop_all_user_pollers(user_id)` ignored its argument** and cancelled every user's
  poller. It now only stops the given user's pollers and cleans up its task map.
- **Restored sessions could show the wrong result** after a restart: the reboot path
  read `myn_result`, which the order loader does not return. It now uses
  `check_result` (with `myn_result` as fallback).
- **`NEXNUM_BASE_URL` from `.env` was ignored** (endpoint hard-coded). The environment
  variable is now honoured.

## Web app (`web/`)

- **First page load showed placeholder branding**: the brand renderer exited early
  because Zomato was already the active brand, so the banner read "Silent Registration
  Check" and the button read "Check Registration" instead of the Zomato title/label.
  Initialisation now forces the first render.
- **Failed checks appeared as "Fresh" in history**: records with status `ERROR`,
  `UNKNOWN`, `CHALLENGE`, `DISABLED` or `RATE_LIMIT` were rendered as "✓ Fresh"
  because they have `registered: false`. They now show "⚠ Error".
- Bumped the `app.js` cache-busting version so browsers fetch the fixed file.

## Verification

- `pytest tests` — 35 passed (previously 3 failed).
- `pyflakes api checkers NexBot` — no undefined names.
- `node --check web/app.js` — syntax OK.
- App boots under uvicorn; `/`, `/static/app.js`, `/api/health`, `/api/platforms` all
  return 200 and every engine reports available.
- Verified that with Playwright unavailable, all engines except BigBasket still load.
