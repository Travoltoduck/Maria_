# Демо на Render

Render подходит для живой демонстрации webhook-бота без прокси PythonAnywhere. Регистрация доступна через GitHub.

**Ограничение:** у бесплатного web service временная файловая система, поэтому SQLite и локальные фотографии могут быть удалены при перезапуске или новом деплое. Не используйте эту конфигурацию для реальных заявок и персональных данных. Для постоянной работы потребуется внешняя база и файловое хранилище либо VPS.

## 1. Создание сервиса

1. Войдите на Render через GitHub.
2. Нажмите **New → Blueprint** и выберите репозиторий `Travoltoduck/Maria_`.
3. Render найдёт `render.yaml`. Подтвердите создание сервиса `maria-age-bot` на Free plan.
4. Заполните секретные переменные:
   - `BOT_TOKEN` — токен BotFather;
   - `ADMIN_CHAT_ID` — сначала `0`;
   - `WEBHOOK_URL` — `https://maria-age-bot.onrender.com` либо фактический URL, если Render выдал другой;
   - `WEBHOOK_SECRET` и `CRON_SECRET` — две разные случайные строки; можно использовать уже созданные для прототипа секреты.

Дождитесь деплоя. Проверка должна отвечать `{"ok":true}`:

```text
https://maria-age-bot.onrender.com/health
```

Если фактический адрес сервиса отличается, обновите `WEBHOOK_URL` в **Environment** и нажмите **Save, rebuild, and deploy**.

## 2. Подключение Telegram

Откройте в браузере, заменив `CRON_SECRET` на значение одноимённой переменной:

```text
https://maria-age-bot.onrender.com/tasks/setup-webhook/CRON_SECRET
```

Успешный ответ содержит `"ok":true`, URL webhook и число ожидающих обновлений. После этого проверьте `/start` в `@testo_maria_bot`.

Добавьте бота в администраторскую группу, выполните `/id`, затем установите полученный отрицательный ID в `ADMIN_CHAT_ID` и перезапустите сервис через **Manual Deploy → Deploy latest commit**.

## 3. Работа без засыпания и напоминания

Бесплатный Render засыпает без входящих запросов. В cron-job.org создайте две задачи:

1. Каждые 5 минут, метод `GET`:
   `https://maria-age-bot.onrender.com/health`
2. Каждые 5 минут, метод `POST`:
   `https://maria-age-bot.onrender.com/tasks/reminders/CRON_SECRET`

Первая поддерживает демо доступным, вторая запускает напоминания и очистку файлов. Для постоянного production-размещения вместо такого обхода нужен платный always-on сервер или VPS.
