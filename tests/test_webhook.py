from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from bot.config import Settings
from bot.webhook import app


@pytest.fixture
def client():
    app.config.update(TESTING=True)
    return app.test_client()


def webhook_settings(tmp_path) -> Settings:
    return Settings(
        bot_token="123456:dummy",
        storage_dir=tmp_path,
        before_after_dir=tmp_path,
        webhook_url="https://example.pythonanywhere.com/",
        webhook_secret="telegram-secret",
        cron_secret="cron-secret",
    )


def test_health_check(client) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json == {"ok": True}


def test_webhook_requires_secret_and_processes_update(client, monkeypatch, tmp_path) -> None:
    settings = webhook_settings(tmp_path)
    process_update = AsyncMock()
    monkeypatch.setattr("bot.webhook.get_settings", lambda: settings)
    monkeypatch.setattr("bot.webhook.process_webhook_update", process_update)
    payload = {"update_id": 123}

    assert client.post("/telegram/webhook", json=payload).status_code == 403
    process_update.assert_not_awaited()

    response = client.post(
        "/telegram/webhook",
        json=payload,
        headers={"X-Telegram-Bot-Api-Secret-Token": "telegram-secret"},
    )
    assert response.status_code == 200
    process_update.assert_awaited_once_with(payload, settings)
    assert settings.webhook_url == "https://example.pythonanywhere.com"


def test_setup_webhook_task(client, monkeypatch, tmp_path) -> None:
    settings = webhook_settings(tmp_path)
    configure = AsyncMock(
        return_value=SimpleNamespace(
            url="https://example.pythonanywhere.com/telegram/webhook",
            pending_update_count=0,
        )
    )
    monkeypatch.setattr("bot.webhook.get_settings", lambda: settings)
    monkeypatch.setattr("bot.webhook.configure_webhook", configure)

    assert client.get("/tasks/setup-webhook/wrong").status_code == 403
    response = client.get("/tasks/setup-webhook/cron-secret")

    assert response.status_code == 200
    assert response.json["ok"] is True
    assert response.json["pending_update_count"] == 0
    configure.assert_awaited_once_with(settings)


def test_reminder_task_requires_secret(client, monkeypatch, tmp_path) -> None:
    settings = webhook_settings(tmp_path)
    process_reminders = AsyncMock()
    monkeypatch.setattr("bot.webhook.get_settings", lambda: settings)
    monkeypatch.setattr("bot.webhook.process_reminders_once", process_reminders)

    assert client.post("/tasks/reminders/wrong").status_code == 403
    process_reminders.assert_not_awaited()

    response = client.post("/tasks/reminders/cron-secret")
    assert response.status_code == 200
    process_reminders.assert_awaited_once_with(settings)
