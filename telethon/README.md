# Telethon SQLite Listener

Телеграм-скрипт на Python с использованием Telethon. 
Читает настройки только из переменных окружения. Умеет:
- подключаться к Telegram по `api_id/api_hash/session_name`;
- выводить список доступных диалогов;
- собирать последние N сообщений выбранного чата;
- слушать новые сообщения в реальном времени и сохранять их в SQLite;
- логировать все действия, обрабатывать ошибки/переподключения.

## Структура
- `main.py` — основной вход, логика Telethon (подключение, сбор истории, live-слушатель).
- `config.py` — конфигурация (`api_id`, `api_hash`, `session_name`, `target_chat_title`) из переменных окружения.
- `db.py` — работа с SQLite (`messages.db`, создание таблицы, `save_message()` с дедупликацией).
- зависимости вынесены в корневой `requirements.txt`.

## Подготовка
1. Перейдите в директорию проекта:
   ```bash
   cd telethon
   ```
2. (Опционально) создать и активировать виртуальное окружение:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   ```
3. Установите зависимости:
   ```bash
   pip install -r ../requirements.txt
   ```
4. Заполните переменные окружения (можно в корневом `.env`):
   - `TELETHON_API_ID` (int) и `TELETHON_API_HASH` (str) взять на https://my.telegram.org/apps
   - `TELETHON_SESSION_NAME` — имя файла сессии (по умолчанию `telethon_session`)
   - `TELETHON_TARGET_CHAT_TITLE` или `TELETHON_TARGET_CHAT_ID` — чтобы сразу выбрать нужный чат (опционально)

## Запуск
```bash
python main.py
```
- При первом запуске Telethon создаст локальный файл сессии (`session_name.session`).
- Скрипт выведет список диалогов, выберет чат (по `target_chat_title` или первый найденный), соберёт последние 100 сообщений и запустит live-слушатель.
- Новые сообщения пишутся в `messages.db` с полями `id, chat_id, sender, text, date`. В консоли будет лаконичный лог вида `[CHAT TITLE] sender: text`.

## Примечания
- Для ручного выбора чата можно указать `target_chat_title` в `config.py` или изменить логику выбора в `main.py`.
- Дедупликация сообщений идёт по паре `(id, chat_id)`.
- Логирование настроено через `logging.basicConfig`; можно увеличить детализацию до DEBUG.

