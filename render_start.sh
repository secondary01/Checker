#!/bin/bash
# NexChecker — single-service start script (Railway / Render).
# Keeps the Telegram polling bot alive: if NexBot/bot.py ever exits
# (e.g. a Telegram 409 Conflict during a redeploy overlap), restart it
# after 5s. Uvicorn stays in the foreground so the platform health check
# keeps passing while the bot restarts in the background.
set -u
PORT="${PORT:-10000}"

(
  while true; do
    python NexBot/bot.py
    echo "[supervisor] NexBot exited with code $?. Restarting in 5s..."
    sleep 5
  done
) &

exec uvicorn api.main:app --host 0.0.0.0 --port "$PORT" --workers 1
