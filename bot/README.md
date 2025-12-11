## Telegram бот с GigaChat

Бот на `telebot`, который отправляет текст пользователя в GigaChat API и возвращает ответ. 
Используется единый корневой `.env`.

### Настройка
- В корне проекта скопируй `.env.example` в `.env` и заполни значения.
- Установи зависимости: `pip install -r ../requirements.txt`.
- Убедись, что у тебя есть файл корневого сертификата `gigachat_ca.pem` (лежит в корне репозитория). При необходимости укажи путь в `GIGACHAT_CA_PATH`.

### Если словил SSL ошибку (self-signed)
В новом терминале сбрось переменную и переустанови CA:
```bash
unset REQUESTS_CA_BUNDLE
python setup_ca.py
python bot.py  # после успешного прогона setup_ca.py
```

### Запуск
```
python bot.py
```

### Команды
- `/start`, `/help` — показать краткую справку.
- `/status` — сколько новых сообщений ждёт выжимки (берутся из `telethon/messages.db`).
- `/summarize` — сделать выжимку по новым (непомеченным) сообщениям и пометить их обработанными.

Бот не отвечает на обычные сообщения, работает только по командам.

### Переменные окружения
- `TELEGRAM_BOT_TOKEN` — токен бота.
- `GIGACHAT_AUTH_KEY` — Base64(ClientID:ClientSecret) из личного кабинета Sber. Вместо него можно задать `CLIENT_ID` и `CLIENT_SECRET`.
- `GIGACHAT_SCOPE` — scope для токена (по умолчанию `GIGACHAT_API_PERS`).
- `GIGACHAT_MODEL` — модель для completions (по умолчанию `GigaChat`).
- `GIGACHAT_CA_PATH` — путь к файлу CA, если нужен свой сертификат.
