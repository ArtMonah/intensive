# Intensive Toolkit

Набор небольших Python-скриптов и ботов для работы с Telegram и GigaChat.
Лишние папки с ботами удалены, оставлены только актуальные модули ниже.

## Быстрый старт
1. Создайте виртуальное окружение и установите общие зависимости:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
   pip install -r requirements.txt
   ```
2. Скопируйте пример переменных и заполните значения (токены/ключи не коммитим):
   ```bash
   cp .env.example .env
   # отредактируйте .env, добавив TELEGRAM_BOT_TOKEN, креды GigaChat и данные Telethon
   ```

## Проекты
- `bot/` — Telegram-бот с интеграцией GigaChat. Запуск: `python bot/bot.py`.
- `telethon/` — сборщик и live-слушатель сообщений в SQLite (`telethon/messages.db`). Запуск: `python telethon/main.py`.
- `flask/` — веб-панель статистики и просмотра сообщений (порт 8000). Запуск: `python flask/app.py`.
- `miniapp/` — облегчённая панель с теми же страницами (порт 8500). Запуск: `python miniapp/app.py`.

Все скрипты читают переменные из общего корневого `.env` и не содержат захардкоженных секретов.

## Переменные окружения
Основные ключи находятся в `.env.example`:
- `TELEGRAM_BOT_TOKEN` — токен Telegram-бота.
- `TELETHON_API_ID`, `TELETHON_API_HASH` — креды Telegram API для Telethon.
- `TELETHON_SESSION_NAME` — имя файла сессии (не коммитим, файл игнорируется).
- `TELETHON_TARGET_CHAT_TITLE` / `TELETHON_TARGET_CHAT_ID` — целевой чат по названию или id (опционально).
- `GIGACHAT_AUTH_KEY` или `CLIENT_ID`/`CLIENT_SECRET` — авторизация GigaChat.
- `GIGACHAT_SCOPE`, `GIGACHAT_MODEL`, `GIGACHAT_CA_PATH` — дополнительные настройки.

## Проверка
Быстрая проверка зависимостей и окружения:
```bash
python -m pip check || true  # убедитесь, что окружение собрано
```
