# NexChecker 🔍

**NexChecker** is a multi-platform registration checker and automated virtual number acquisition bot. It verifies whether mobile numbers are registered across major Indian consumer platforms and auto-receives OTPs via NexNum.

## Supported Platforms

All eight platforms are available in the website (platform chips + **Engines** tab) and in
the bot (`/zomato`, `/flipkart`, `/myntra`, `/bigbasket`, `/meesho`, `/amazon`, `/swiggy`,
`/zepto`).

| Platform | Engine | Works out of the box |
|---|---|---|
| 🛍 **Flipkart** | Direct HTTP status lookup | ✅ |
| ✨ **Meesho** | Upstream Meesho/Jamuni API | ✅ |
| 👗 **Myntra** | Upstream API, Playwright fallback | ✅ |
| 🍽 **Zomato** | NexZomato service / saved token, else shared browser engine | ✅ (browser engine) |
| 🥬 **BigBasket** | Saved session + HTTP / real-Chrome, else shared browser engine | ✅ (browser engine) |
| 📦 **Amazon** | Shared browser engine (sign-in + forgot-password flow) | ✅ |
| 🛵 **Swiggy** | Shared browser engine (sign-in check API) | ✅ |
| ⚡ **Zepto** | Playwright + AWS WAF wait | ✅ |
| 👕 **AJIO** | Shared browser engine (sign-in page) | ✅ |
| 💄 **Nykaa** | Shared browser engine (sign-in page) | ✅ |
| 🟢 **Blinkit** | Shared browser engine (login sheet) | ✅ |
| 🧺 **JioMart** | Shared browser engine (sign-in page) | ✅ |
| 🍕 **Domino's** | Shared browser engine (sign-in page) | ✅ |

## Deploy on Render

A root `Dockerfile` and a `render.yaml` blueprint are included.

**Blueprint way:** push the project to GitHub → Render → *New → Blueprint* → pick
the repo. Render creates the web app and the Telegram bot worker; it asks for
`BOT_TOKEN` and `ADMIN_ID` (from @BotFather) during setup.

**Single service way:** Render → *New → Web Service* → repo → Runtime *Docker* →
Dockerfile path `Dockerfile`. Set `ALLOW_GUEST_ACCESS=true`, and optionally
`BOT_TOKEN` / `ADMIN_ID`.

The app binds to Render's `$PORT` automatically and answers `/api/health`.

What to expect:

| Plan | Browser platforms | Flipkart / Meesho / Myntra | RAM |
|------|-------------------|---------------------------|-----|
| Free (512 MB) | No — Chromium cannot run | Yes | build with `INSTALL_BROWSER=0` |
| Starter (2 GB) | Yes | Yes | `INSTALL_BROWSER=1` (default) |

`render.yaml` builds the free web service with `INSTALL_BROWSER=0`. On a paid
instance change that build arg to `1` (or remove it) and set
`NEX_AUTO_SETUP_BROWSER=1`.

Render's filesystem is ephemeral: history, `sessions/` and `data/` are wiped on
every deploy or restart. Attach a Render Disk at `/app/data` to keep history.
Free web services also sleep after ~15 minutes idle, so the first visit after a
pause takes 30-60 s.

## Run on Termux (Android)

```bash
pkg install git python
cd NexChecker
bash termux-setup.sh start
```

Then open `http://localhost:8000` in the phone browser. `termux-setup.sh` installs
Python, the Termux dependency set (`requirements-termux.txt`) and creates `.env`
if it is missing.

**What works:** the website, single checks, batch, history, the Telegram bot, and
Flipkart/Meesho/Myntra (they need no browser).
**What does not:** Swiggy, Zepto, Amazon, AJIO, Nykaa, Blinkit, JioMart, Domino's,
Zomato and BigBasket — Playwright's Chromium has no Termux build, so those need a
Windows/macOS/Linux PC. The app says so plainly instead of failing silently.

## Interface

The web UI ships with the "Aurora Glass" look: animated aurora background, frosted
cards, a floating dock navigation and a light/dark switch in the header (the choice
is remembered on the device). Styling lives in `web/style.css` (base) plus
`web/skin.css` (design layer); the theme switch is `web/theme.js`.

## Browser identity (User-Agent)

All engines share one realistic desktop-Chrome identity from
`checkers/user_agent.py` — User-Agent, matching `Sec-CH-UA` client hints and
language headers — so checks look like a normal browser rather than a script and
work the same no matter which browser (or machine) NexChecker runs on. Set
`NEX_USER_AGENT` to use a different string; `MEESHO_USER_AGENT` and
`MYNTRA_USER_AGENT` override just the bot clients.

## Browser engine setup (automatic)

Every browser-based engine goes through `checkers/browser_engine.py`, which tries
in order: Playwright's Chromium → **Google Chrome already installed** → **Microsoft
Edge already installed** → download Chromium once and retry.

That means a normal Windows/macOS machine needs **no setup at all** — Chrome is
already there. Only a bare server has to download once, and it does that by itself:

- **At startup**, if no browser is found, NexChecker downloads one in the background.
- **From the website**, the Engines tab shows a **Set up browser engine** button; one
tap starts the same download and the status updates live.
- **Manually**, if you prefer: `python checkers/browser_engine.py` reports what is
  available and installs it when missing.

`GET /api/engines/status` (used by the website) reports `available`, `installing`,
`launch_error` and a plain-language `hint`. `GET /api/platforms` reports
`status: active | installing | needs_setup` with a `setup_hint` for each platform.

## Features
- 🔍 Multi-platform silent account registration checks
- 📱 Auto-buy virtual number + OTP polling via NexNum
- 📋 Native copy buttons (OTP + Full SMS)
- 🔄 Session restore on bot restart
- ☁️ Runs on AWS with systemd auto-restart

## Setup

```bash
# 1. Clone
git clone https://github.com/YOUR_USERNAME/NexChecker.git
cd NexChecker/NexBot

# 2. Create venv
python3 -m venv .venv
source .venv/bin/activate   # Linux
.venv\Scripts\activate      # Windows

# 3. Install deps
pip install -r requirements.txt
# The browser engine downloads itself on first start (or: python checkers/browser_engine.py)

# 4. Configure
cp .env.example .env
# Edit .env with your BOT_TOKEN and NEXNUM_API_KEY

# 5. Warmup browser profile (first time only)
python warmup.py

# 6. Run
python bot.py
```

## Use It As A Website And A Bot

The same deployment serves both entry points:

| Entry point | How it works | History identity |
|---|---|---|
| **Telegram bot** | `@YourBot` with `/myntra`, `/flipkart`, `/zomato`, WebApp button | Telegram user id |
| **Website** (`/`) | Open the URL in any browser on phone or desktop | Anonymous guest id (per browser) |
| **Telegram WebApp** | Same URL opened from the bot menu button | Signed Telegram user id |

The website and the WebApp are the same page. When it is opened inside Telegram the
signed `initData` payload is verified server-side; when it is opened in a normal browser
the page uses an anonymous guest session, so checks, batch scanning and history work
without Telegram.

Guest access is controlled by one setting in `.env`:

```bash
ALLOW_GUEST_ACCESS=true    # website + bot (default)
ALLOW_GUEST_ACCESS=false   # Telegram-only: browsers see the "Open on Telegram" gate
```

Guest history is partitioned per browser (`X-Guest-ID` from `localStorage`), so clearing
site data starts a fresh history. To require login for the site, set
`ALLOW_GUEST_ACCESS=false` — the bot is unaffected either way.

## Environment Variables

| Variable | Description |
|---|---|
| `BOT_TOKEN` | Telegram bot token from @BotFather |
| `NEXNUM_API_KEY` | NexNum API key |
| `API_ACCESS_KEY` | Dedicated security key for API consumers (`X-API-Key`) |
| `ALLOW_GUEST_ACCESS` | `true` (default) = site works in any browser; `false` = Telegram-only |

## Targeted Virtual Number Purchase API

Endpoint for purchasing numbers filtered by silent registration status:
- **`POST /api/v1/purchase`** (or `/api/purchase`)

### Request Headers
- `X-API-Key`: Dedicated API access key (if configured on server)
- `X-NexNum-Key`: Caller's NexNum API key (or pass in request JSON as `api_key`)

### Request Body
```json
{
  "platform": "zomato",
  "target_status": "NOT_REGISTERED",
  "service_code": "dy",
  "country_code": "22",
  "max_attempts": 5,
  "api_key": "YOUR_NEXNUM_KEY"
}
```

### Successful Response (`200 OK`)
```json
{
  "success": true,
  "order_id": "1791225496122425077082",
  "phone_number": "919876543210",
  "clean_mobile": "9876543210",
  "platform": "zomato",
  "status": "NOT_REGISTERED",
  "cost": 9.0,
  "attempts_taken": 2,
  "discarded_orders": [
    {
      "order_id": "1791225496122425077081",
      "phone_number": "919876543211",
      "status": "REGISTERED",
      "cancellation": "QUEUED_DEFERRED"
    }
  ],
  "nexnum_direct_usage": {
    "get_status_url": "https://nexnum.in/stubs/handler_api.php?action=getStatus&id=1791225496122425077082&api_key=YOUR_NEXNUM_KEY",
    "cancel_url": "https://nexnum.in/stubs/handler_api.php?action=setStatus&id=1791225496122425077082&status=8&api_key=YOUR_NEXNUM_KEY"
  }
}
```

Caller uses the returned `order_id` directly with [NexNum API Documentation](https://nexnum.in/en/api-docs) to poll SMS/OTP (`action=getStatus`) or complete activations (`action=setStatus&status=6`).

## Deploy (AWS / Linux)

```bash
sudo systemctl start nexchecker
sudo systemctl status nexchecker
sudo journalctl -u nexchecker -f   # live logs
```
