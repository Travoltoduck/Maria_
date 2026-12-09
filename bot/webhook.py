import asyncio
import hmac
import logging
from typing import Any

from flask import Flask, abort, jsonify, request

from bot.config import get_settings
from bot.runtime import process_reminders_once, process_webhook_update
from bot.setup_webhook import configure_webhook

logger = logging.getLogger(__name__)
app = Flask(__name__)


def secret_matches(received: str | None, expected: str | None) -> bool:
    return bool(expected and received and hmac.compare_digest(received, expected))


def run_async(coroutine: Any) -> Any:
    return asyncio.run(coroutine)


@app.get("/health")
def health() -> dict[str, bool]:
    return {"ok": True}


@app.post("/telegram/webhook")
def telegram_webhook() -> Any:
    settings = get_settings()
    received = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
    if not secret_matches(received, settings.webhook_secret):
        abort(403)
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        abort(400)
    try:
        run_async(process_webhook_update(payload, settings))
    except Exception:
        logger.exception("Ошибка обработки Telegram update")
        abort(500)
    return jsonify(ok=True)


@app.route("/tasks/setup-webhook/<secret>", methods=["GET", "POST"])
def setup_webhook_task(secret: str) -> Any:
    settings = get_settings()
    if not secret_matches(secret, settings.cron_secret):
        abort(403)
    try:
        webhook = run_async(configure_webhook(settings))
    except Exception:
        logger.exception("Ошибка установки Telegram webhook")
        abort(500)
    return jsonify(
        ok=True,
        url=webhook.url,
        pending_update_count=webhook.pending_update_count,
    )


@app.post("/tasks/reminders/<secret>")
def reminders(secret: str) -> Any:
    settings = get_settings()
    if not secret_matches(secret, settings.cron_secret):
        abort(403)
    try:
        run_async(process_reminders_once(settings))
    except Exception:
        logger.exception("Ошибка обработки напоминаний по расписанию")
        abort(500)
    return jsonify(ok=True)
