# Бесплатный запуск на PythonAnywhere

Этот вариант использует webhook вместо long polling. Telegram отправляет события на web-app, поэтому постоянно запущенный процесс не нужен. SQLite-база и фотографии хранятся на диске аккаунта.

Ограничения бесплатного Beginner-тарифа: один web-app, 512 МБ диска, ограниченный исходящий доступ и продление web-app в панели раз в месяц. Для прототипа с несколькими заявками в день этого достаточно.

Ниже `USERNAME` — имя аккаунта PythonAnywhere. Его нужно заменить во всех командах и настройках.

## 1. Код и зависимости

Создайте бесплатный Beginner-аккаунт и откройте Bash Console. Автоматическая подготовка выполняется одной связкой команд:

```bash
git clone https://github.com/Travoltoduck/Maria_.git /home/USERNAME/maria-bot
cd /home/USERNAME/maria-bot
bash deployment/bootstrap_pythonanywhere.sh
nano .env
```

Скрипт установит зависимости, создаст `.env` с правильными абсолютными путями и сгенерирует обе секретные строки. В редакторе замените только `BOT_TOKEN`; остальные значения уже заполнены. Если `.env` существует, скрипт не перезаписывает его.

Ниже показан итоговый формат файла для ручной проверки:

```dotenv
BOT_TOKEN=токен_от_BotFather
ADMIN_CHAT_ID=0
ADMIN_USERNAME=Kseniya_ztr
DATABASE_URL=sqlite+aiosqlite:////home/USERNAME/maria-bot/data/bot.db
STORAGE_DIR=/home/USERNAME/maria-bot/data/files
BEFORE_AFTER_DIR=/home/USERNAME/maria-bot/data/before_after
TIMEZONE=Europe/Moscow
ENABLE_BEFORE_AFTER=false
WEBHOOK_URL=https://USERNAME.pythonanywhere.com
WEBHOOK_SECRET=первая_секретная_строка
CRON_SECRET=вторая_секретная_строка
```

Не отправляйте `.env` в GitHub и не публикуйте секретные строки.

## 2. Web-app

В разделе **Web** создайте **Manual configuration** на Python 3.12 и укажите:

- **Source code:** `/home/USERNAME/maria-bot`
- **Working directory:** `/home/USERNAME/maria-bot`

Откройте WSGI configuration file и замените его содержимое кодом из `deployment/pythonanywhere_wsgi.py`. Подставлять имя аккаунта не нужно:

```python
import sys
from pathlib import Path

from dotenv import load_dotenv

project = Path.home() / "maria-bot"
sys.path.insert(0, str(project))
load_dotenv(project / ".env")

from bot import webhook  # noqa: E402

application = webhook.app
```

Нажмите **Reload**. Проверка должна отвечать `{"ok": true}`:

```text
https://USERNAME.pythonanywhere.com/health
```

## 3. Подключение Telegram

В Bash Console выполните:

```bash
cd /home/USERNAME/maria-bot
python3.12 -m bot.setup_webhook
```

Команда установит webhook с проверкой заголовка `X-Telegram-Bot-Api-Secret-Token`. После этого `/start` должен работать в `@testo_maria_bot`.

Добавьте бота в администраторскую группу и выполните там `/id`. Впишите полученный отрицательный ID в `ADMIN_CHAT_ID`, сохраните `.env` и снова нажмите **Reload**.

## 4. Напоминания

На новых бесплатных аккаунтах scheduled tasks недоступны, поэтому используется внешний планировщик. В бесплатном аккаунте cron-job.org создайте задачу:

- **URL:** `https://USERNAME.pythonanywhere.com/tasks/reminders/CRON_SECRET`
- **Method:** `POST`
- **Schedule:** каждые 5 минут

Здесь `CRON_SECRET` нужно заменить второй секретной строкой из `.env`. Напоминания также не содержат фотографий или токена в своих логах.

## 5. Обновление и обслуживание

После изменений в GitHub:

```bash
cd /home/USERNAME/maria-bot
git pull --ff-only
python3.12 -m pip install --user -e .
```

Затем нажмите **Reload** в разделе **Web**. База и файлы из `data/` при обновлении сохраняются.

Раз в месяц проверьте раздел **Web** и продлите бесплатный web-app кнопкой в панели. Для публичного запуска с реальными персональными данными этот иностранный хостинг не заменяет требуемое российское размещение.
