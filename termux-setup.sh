#!/data/data/com.termux/files/usr/bin/bash
# =============================================================================
# NexChecker — Termux (Android) setup
#
#   bash termux-setup.sh          install everything
#   bash termux-setup.sh start    install if needed, then run the web app
#
# What works on Termux: the website, single checks, batch, history, and the
# platforms that need no browser (Flipkart, Meesho, Myntra) plus the Telegram bot.
# What does not: Swiggy, Zepto, Amazon, AJIO, Nykaa, Blinkit, JioMart, Domino's,
# Zomato, BigBasket — those need a real desktop browser. Run those on a PC.
# =============================================================================
set -e

cd "$(dirname "$0")"

PORT="${PORT:-8000}"
MODEL="${1:-}"

say() { printf '\n\033[1;36m▸ %s\033[0m\n' "$1"; }

say "Updating Termux packages"
pkg update -y

say "Installing Python"
pkg install -y python

say "Installing Python dependencies (no browser engine on Android)"
python -m pip install --upgrade pip
python -m pip install -r requirements-termux.txt

if [ ! -f .env ]; then
  say "Creating .env from .env.example (fill BOT_TOKEN later if you want the bot)"
  cp .env.example .env
fi

mkdir -p data sessions

say "Allowing checks to keep running while the screen is off"
command -v termux-wake-lock >/dev/null 2>&1 && termux-wake-lock || true

if [ "$MODEL" = "start" ]; then
  say "Starting NexChecker on http://localhost:${PORT}"
  echo "Open that address in your phone browser. Stop with Ctrl+C."
  exec python -m uvicorn api.main:app --host 0.0.0.0 --port "${PORT}"
fi

cat <<EOF

Setup finished. Start the app with:

    bash termux-setup.sh start

or directly:

    python -m uvicorn api.main:app --host 0.0.0.0 --port ${PORT}

Then open http://localhost:${PORT} in your phone browser.
On Termux, browser-based platforms stay unavailable; Flipkart, Meesho and
Myntra work normally.
EOF
