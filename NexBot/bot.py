"""NexBot — Entry point.

No API key, no buying, no third-party service — every feature is open to
everyone. Two ways to check a number:
  1. Check All — one number, every platform at once (button or /checkall).
  2. Direct check — tap one platform (or /<platform>), send a number, get
     that platform's verdict only.

To add a new platform: just add a PlatformDef to utils/platforms.py.
bot.py loops over PLATFORMS automatically — zero manual wiring needed.

Run:  python bot.py
"""
import asyncio
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NEXCHECKER_ROOT = ROOT.parent   # D:/Nex-Projects/NexChecker
CHECKERS_DIR = NEXCHECKER_ROOT / "checkers"
for p in (str(ROOT), str(NEXCHECKER_ROOT), str(CHECKERS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from telebot.async_telebot import AsyncTeleBot
from telebot.types import BotCommand, MenuButtonWebApp, WebAppInfo

from utils.config import BOT_TOKEN, WEBAPP_URL
from handlers.start import StartHandler
from handlers.callbacks import CallbackHandler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("NexBot")

# ── Bot instance ──────────────────────────────────────────────────────────────
bot = AsyncTeleBot(BOT_TOKEN, parse_mode="HTML")

# ── Platform registry ─────────────────────────────────────────────────────────
from utils.platforms import get_platforms
PLATFORMS = get_platforms()

# ── Handler instances ─────────────────────────────────────────────────────────
start_hdlr = StartHandler(bot)
cb_hdlr    = CallbackHandler(bot, start_hdlr=start_hdlr)

# ─────────────────────────────────────────────────────────────────────────────
# Command handlers — shared commands + one /<platform> per platform
# ─────────────────────────────────────────────────────────────────────────────

@bot.message_handler(commands=["start"])
async def cmd_start(msg):
    await start_hdlr.handle_start(msg)

@bot.message_handler(commands=["mystats"])
async def cmd_stats(msg):
    await start_hdlr.handle_mystats(msg)

@bot.message_handler(commands=["help"])
async def cmd_help(msg):
    await start_hdlr.handle_help(msg)

@bot.message_handler(commands=["webapp", "app"])
async def cmd_webapp(msg):
    await start_hdlr.handle_webapp(msg)

@bot.message_handler(commands=["checkall"])
async def cmd_checkall(msg):
    await start_hdlr.handle_checkall_command(msg)

# Dynamically register /<platform> commands — each opens a direct check
def _make_platform_handler(platform_key: str):
    async def _handler(msg):
        await start_hdlr.handle_direct_command(msg, platform_key)
    return _handler

for _key in PLATFORMS:
    bot.message_handler(commands=[PLATFORMS[_key].command])(
        _make_platform_handler(_key)
    )


# ── Intercept number input (any plain text while waiting for a number) ───────
@bot.message_handler(func=lambda m: m.content_type == "text" and not m.text.startswith("/"))
async def catch_text(msg):
    await start_hdlr.handle_text_message(msg)


# ─────────────────────────────────────────────────────────────────────────────
# Callback dispatcher — handles nex: callbacks (legacy buttons reopen home)
# ─────────────────────────────────────────────────────────────────────────────

@bot.callback_query_handler(func=lambda c: (
    c.data.startswith("nex:") or
    c.data.startswith("myntra_")
))
async def cb_dispatch(call):
    await cb_hdlr.dispatch(call)


# ─────────────────────────────────────────────────────────────────────────────
# Startup / shutdown
# ─────────────────────────────────────────────────────────────────────────────

async def set_commands() -> None:
    """Register all platform commands + shared commands with Telegram and set WebApp menu."""
    commands = [
        BotCommand("start",   "Start the bot / main menu"),
        BotCommand("checkall", "Check one number on all platforms"),
        BotCommand("webapp",  "Launch NexChecker WebApp"),
        BotCommand("mystats", "View your check statistics"),
        BotCommand("help",    "Show help & usage"),
    ]
    for platform in PLATFORMS.values():
        commands.append(BotCommand(platform.command, platform.description))
    await bot.set_my_commands(commands)

    # Set Telegram chat menu button to launch WebApp directly
    try:
        await bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(type="web_app", text="🚀 WebApp", web_app=WebAppInfo(url=WEBAPP_URL))
        )
        logger.info("✅ Telegram chat menu button configured with WebApp URL: %s", WEBAPP_URL)
    except Exception as exc:
        logger.warning("Could not set Telegram chat menu button: %s", exc)


_startup_tasks: list[asyncio.Task] = []
_shutdown_done:  bool               = False


async def on_shutdown() -> None:
    """Graceful shutdown — cancel tasks, close sessions, save state cleanly."""
    global _shutdown_done
    if _shutdown_done:
        return
    _shutdown_done = True

    logger.info("⏹  Shutting down NexBot…")

    # 1. Stop Telegram polling & session
    try:
        bot.stop_polling()
    except Exception:
        pass
    try:
        await bot.close_session()
    except Exception:
        pass

    # 2. Cancel any pending startup background tasks
    for t in _startup_tasks:
        if t and not t.done():
            t.cancel()
    if _startup_tasks:
        await asyncio.gather(*_startup_tasks, return_exceptions=True)
    _startup_tasks.clear()

    # 3. Shutdown all platform checkers (save Playwright state, close Chrome, etc.)
    for key, platform in PLATFORMS.items():
        try:
            await platform.checker.shutdown()
        except Exception as exc:
            logger.debug("Shutdown notice for %s: %s", key, exc)

    logger.info("✅ NexBot stopped cleanly.")


import os

WEBHOOK_URL = os.getenv("WEBHOOK_URL", "").rstrip("/")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")


async def run_webhook(webhook_url: str) -> None:
    """Run the bot in webhook mode (production)."""
    endpoint = f"{webhook_url}/bot/webhook"
    logger.info("Setting Telegram webhook: %s", endpoint)
    await bot.remove_webhook()
    await bot.set_webhook(
        url=endpoint,
        secret_token=WEBHOOK_SECRET or None,
        drop_pending_updates=True,
    )
    logger.info("✅ Telegram webhook active. Updates processed via FastAPI /bot/webhook.")


async def main() -> None:
    if not BOT_TOKEN:
        logger.critical("BOT_TOKEN not set in .env — exiting.")
        sys.exit(1)

    me = await bot.get_me()
    logger.info("✅ Bot started: @%s", me.username)

    await set_commands()

    # Start all platform checkers in background
    for key, platform in PLATFORMS.items():
        t = asyncio.create_task(platform.checker.startup(), name=f"{key}_startup")
        _startup_tasks.append(t)
        if platform.needs_warmup:
            logger.info("Playwright startup running in background... (%s)", key)

    if WEBHOOK_URL:
        await run_webhook(WEBHOOK_URL)
        logger.info("Bot running in WEBHOOK mode — waiting for events…")
        try:
            await asyncio.Event().wait()
        except (KeyboardInterrupt, SystemExit, asyncio.CancelledError):
            pass
        finally:
            await asyncio.shield(on_shutdown())
    else:
        logger.info("Polling started…")
        try:
            await bot.polling(none_stop=True, interval=0, timeout=20, skip_pending=True)
        except (KeyboardInterrupt, SystemExit, asyncio.CancelledError):
            pass
        finally:
            await asyncio.shield(on_shutdown())


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass   # suppress "^C" traceback — on_shutdown already ran inside main()
