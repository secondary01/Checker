# NexChecker — Quick Start (2 minutes)

NexChecker checks whether an Indian mobile number already has an account on
Zomato, Flipkart, Meesho, BigBasket, Myntra, Swiggy, Zepto, Amazon, AJIO, Nykaa,
Blinkit, JioMart or Domino's — without sending any OTP to that number. It runs as a **website** and as a **Telegram bot**
from the same folder.

---

## 1. Install once

```bash
cd NexChecker
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# Nothing else to install: the browser engine sets itself up on first start.
```

## 2. Add your settings

```bash
cp .env.example .env
```

Open `.env` and set at least:

| Setting | What it is |
|---|---|
| `BOT_TOKEN` | Telegram bot token from @BotFather (needed for the bot) |
| `NEXNUM_API_KEY` | NexNum key (only for buying virtual numbers) |
| `ZOMATO_CHECKER_URL` | Optional: URL of the separate NexZomato service |

Everything else has a sensible default.

## 3. Start it

```bash
python -m uvicorn api.main:app --host 0.0.0.0 --port 3000
```

Now open **http://localhost:3000** on your phone or PC.

The Telegram bot runs separately:

```bash
cd NexBot
python bot.py
```

---

## What works right away

These three need no extra setup:

- **Flipkart** — direct registry lookup
- **Meesho** — upstream Meesho API
- **Myntra** — upstream Myntra API

The remaining ten run on a real browser, which NexChecker sets up by itself. If
the **Engines** tab still shows an amber dot, tap **Set up browser engine** once:

| Platform | One-time setup |
|---|---|
| Zomato | optional speed-up: `ZOMATO_CHECKER_URL`, or a token in `zomato_accounts/` (works without it too) |
| BigBasket | optional speed-up: `python bb_save_state.py` (works without it too) |
| Amazon / Swiggy / Zepto / AJIO / Nykaa / Blinkit / JioMart / Domino's | nothing — the browser engine sets itself up (Engines tab → **Set up browser engine**) |

---

## Using the website

- **Home** — pick a platform, type a number, tap the big button.
- **Check all platforms at once** — one tap scans every engine in parallel and
  shows a row-by-row table you can copy.
- **Batch** — paste up to 50 numbers, export the results as CSV.
- **History** — every check is saved on the server per browser/Telegram user.
  Long-press a row to delete it.
- **Engines** — see which engines are live and what the rest need.

## Using the bot

```text
/start      open the menu
/flipkart   9876543210
/myntra     9876543210
/bigbasket  9876543210
/meesho     9876543210
/amazon     9876543210
/swiggy     9876543210
/zepto      9876543210
/zomato     9876543210
/ajio       9876543210
/nykaa      9876543210
/blinkit    9876543210
/jiomart    9876543210
/dominos    9876543210
/webapp     open the website inside Telegram
```

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| "browser engine could not start" | Open the Engines tab and tap **Set up browser engine**, or run `python checkers/browser_engine.py`. On Linux servers also run `playwright install-deps chromium`. |
| "BigBasket needs setup" | Tap **Set up browser engine**; `python bb_save_state.py` makes it faster |
| "Zomato needs setup" | Tap **Set up browser engine**; `ZOMATO_CHECKER_URL` makes it faster |
| Site asks to open Telegram | Set `ALLOW_GUEST_ACCESS=true` in `.env` |
| Bot does not reply | Check `BOT_TOKEN` and that `python bot.py` is running |

Health check: open `http://localhost:3000/api/health` — it lists which engines are loaded.
