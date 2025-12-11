# Flask Dashboard

Небольшое веб-приложение для просмотра статистики и сообщений из `telethon/messages.db`.
Использует общий `.env` и базу `telethon/messages.db`.

## Быстрый старт
```bash
cd flask
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r ../requirements.txt
python app.py  # запустит на 0.0.0.0:8000
```

## Страницы
- `/` — статистика: всего сообщений, сколько обработано (`is_summarized=1`), не обработано, время последней выжимки. Время выводится в GMT+11.
- `/messages` — полный список сообщений с датой/временем (переведены в GMT+11), флагом обработано/новое.

## Зависимости
- Flask (см. корневой `requirements.txt`)

## Требования
- Файл БД: `../telethon/messages.db` (путь относительно репозитория). Если отсутствует, приложение завершится с ошибкой.

