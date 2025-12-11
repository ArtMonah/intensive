# MiniApp Dashboard

Отдельное мини-приложение (не зависит от основного Flask-сайта) для просмотра статистики и сообщений из `telethon/messages.db`. 
Использует общий `.env`.

## Запуск
```bash
cd miniapp
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r ../requirements.txt
python app.py  # поднимет на 0.0.0.0:8500
```

## Страницы
- `/` — статистика: всего сообщений, обработано (`is_summarized=1`), не обработано, время последней выжимки (в GMT+11).
- `/messages` — список сообщений с локальным временем (GMT+11) и статусом.

## Зависимости
- Flask (см. корневой `requirements.txt`)

## Требования
- Файл БД: `../telethon/messages.db` (путь относительно репозитория). Если его нет — приложение завершится с ошибкой.

