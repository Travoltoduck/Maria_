#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="${HOME}/maria-bot"
PYTHON_BIN="python3.12"

if [[ ! -d "${PROJECT_DIR}/.git" ]]; then
    git clone https://github.com/Travoltoduck/Maria_.git "${PROJECT_DIR}"
fi

cd "${PROJECT_DIR}"
"${PYTHON_BIN}" -m pip install --user -e .

if [[ ! -f .env ]]; then
    cp .env.example .env
    "${PYTHON_BIN}" - <<'PY'
import secrets
from pathlib import Path

project = Path.cwd()
home = Path.home()
env_path = project / ".env"
values = {
    "DATABASE_URL": f"sqlite+aiosqlite:///{project / 'data' / 'bot.db'}",
    "STORAGE_DIR": str(project / "data" / "files"),
    "BEFORE_AFTER_DIR": str(project / "data" / "before_after"),
    "WEBHOOK_URL": f"https://{home.name}.pythonanywhere.com",
    "WEBHOOK_SECRET": secrets.token_urlsafe(32),
    "CRON_SECRET": secrets.token_urlsafe(32),
}
lines = env_path.read_text(encoding="utf-8").splitlines()
for index, line in enumerate(lines):
    key = line.split("=", 1)[0]
    if key in values:
        lines[index] = f"{key}={values[key]}"
env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
env_path.chmod(0o600)
PY
    echo "Создан ${PROJECT_DIR}/.env с путями и случайными секретами."
else
    echo "Существующий ${PROJECT_DIR}/.env сохранён без изменений."
fi

echo "Теперь выполните: cd ${PROJECT_DIR} && nano .env"
echo "Замените BOT_TOKEN на токен от BotFather; остальные значения уже заполнены."
