# Maria Age Bot

Telegram-бот: квиз из 8 вопросов, определение типа старения, передача фото администратору, ручная визуализация и возврат результата клиенту.

## Запуск

1. Скопируйте `.env.example` в `.env` и укажите `BOT_TOKEN`.
2. Добавьте бота в администраторскую группу и выполните там `/id`.
3. Укажите полученный отрицательный ID в `ADMIN_CHAT_ID`.
4. Для локальных фотографий «до/после» используйте `data/before_after/`. Эта папка и `.env` не попадают в Git.
5. Запустите:

```bash
docker compose up -d --build
docker compose logs -f bot
```

Без Docker для разработки:

```bash
python -m pip install -e ".[dev]"
python -m bot
```

Остановка: `docker compose down`. Данные сохраняются в Docker volume `bot_data`.

Для живого демо без VPS подготовлен [деплой на Render](deployment/render.md). Бесплатный Render имеет временную файловую систему и не подходит для реальных заявок без внешнего хранилища. [Вариант для PythonAnywhere](deployment/pythonanywhere.md) сохранён для справки, но бесплатные аккаунты могут не соединяться с Telegram из-за ограничений исходящего прокси.

## Проверка прототипа

1. Откройте `@testo_maria_bot` и отправьте `/start instagram`.
2. Подтвердите согласие и пройдите квиз.
3. Отправьте тестовое селфи.
4. В администраторской группе ответьте готовым изображением на карточку с исходным фото.
5. Проверьте визуализацию, план, кнопку «РАЗБОР» и переход к администратору.
6. В группе доступны команды `/stats`, `/links` и `/qr` (QR для сертификатов).

Ссылки источников после появления публичного username:

- `https://t.me/testo_maria_bot?start=instagram`
- `https://t.me/testo_maria_bot?start=vk`
- `https://t.me/testo_maria_bot?start=telegram`
- `https://t.me/testo_maria_bot?start=certificate`

## CI и автодеплой

Готовые workflow находятся в `deployment/workflows/`. Чтобы активировать их, скопируйте файлы в `.github/workflows/` и отправьте изменения от аккаунта с разрешением `workflow`.

Проверка `CI` запускает Ruff и pytest. Workflow `Deploy` запускается вручную в GitHub Actions. Для него нужны секреты `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY` и `DEPLOY_PATH`. На сервере должен быть клон этого репозитория, настроенный `.env`, Docker и Docker Compose.

## Команды разработки

```bash
ruff check .
pytest -q
```

Фотографии пользователей, токены и файлы базы данных не коммитятся. Публичный запуск с реальными данными требует утверждённых текстов согласия и российского размещения базы.
