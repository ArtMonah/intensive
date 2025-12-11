"""
Telegram bot that forwards user messages to GigaChat and replies
with the generated answer.
"""

from __future__ import annotations

import base64
import os
import sqlite3
import textwrap
import uuid
from pathlib import Path
from typing import Iterable, Optional, Sequence, Tuple

import requests
import telebot
from dotenv import load_dotenv

OAUTH_URL = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
COMPLETIONS_URL = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"
DEFAULT_SCOPE = "GIGACHAT_API_PERS"
DEFAULT_MODEL = "GigaChat"
TELETHON_DB = Path(__file__).resolve().parent.parent / "telethon" / "messages.db"
SUMMARY_MAX_SENTENCES = 10
SUMMARY_CHAR_BUDGET = 8000  # ограничим объем текста для промпта


def load_env() -> None:
    """
    Load environment variables from project-level .env file.
    Falls back to current working directory for overrides.
    """
    dotenv_path = Path(__file__).resolve().parent.parent / ".env"
    load_dotenv(dotenv_path=dotenv_path)
    load_dotenv()


def resolve_ca_bundle() -> object:
    """
    Decide which CA bundle to use for TLS verification.
    """
    env_path = os.getenv("GIGACHAT_CA_PATH")
    if env_path:
        ca = Path(env_path).expanduser()
        if ca.is_file():
            return str(ca)

    project_root = Path(__file__).resolve().parent.parent
    bundled = project_root / "gigachat_ca.pem"
    if bundled.is_file():
        return str(bundled)

    # Fallback to system store
    return True


def get_auth_key() -> str:
    """
    Obtain the Basic auth key for token requests.
    """
    auth_key = os.getenv("GIGACHAT_AUTH_KEY")
    if auth_key:
        return auth_key.strip()

    client_id = os.getenv("CLIENT_ID")
    client_secret = os.getenv("CLIENT_SECRET")
    if client_id and client_secret:
        raw = f"{client_id}:{client_secret}".encode("utf-8")
        return base64.b64encode(raw).decode("ascii")

    raise RuntimeError("Set GIGACHAT_AUTH_KEY or CLIENT_ID and CLIENT_SECRET in .env")


def fetch_access_token(scope: Optional[str] = None) -> str:
    """
    Request an access token from GigaChat.
    """
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
        "RqUID": str(uuid.uuid4()),
        "Authorization": f"Basic {get_auth_key()}",
    }
    data = {"scope": scope or os.getenv("GIGACHAT_SCOPE", DEFAULT_SCOPE)}
    verify = resolve_ca_bundle()

    resp = requests.post(OAUTH_URL, headers=headers, data=data, timeout=30, verify=verify)
    resp.raise_for_status()
    token = resp.json().get("access_token")
    if not token:
        raise RuntimeError("Token not found in OAuth response")
    return token


def send_to_gigachat(prompt: str) -> str:
    """
    Send the user prompt to GigaChat and return the reply text.
    """
    if not prompt.strip():
        raise ValueError("Prompt is empty")

    token = fetch_access_token()
    verify = resolve_ca_bundle()
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Authorization": f"Bearer {token}",
    }
    model = os.getenv("GIGACHAT_MODEL", DEFAULT_MODEL)
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "Ты — дружелюбный помощник Telegram-бота.",
            },
            {"role": "user", "content": prompt},
        ],
    }

    resp = requests.post(
        COMPLETIONS_URL,
        headers=headers,
        json=payload,
        timeout=60,
        verify=verify,
    )
    resp.raise_for_status()
    data = resp.json()

    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError(f"Unexpected response from GigaChat: {data}")

    return choices[0]["message"]["content"].strip()


def build_bot() -> telebot.TeleBot:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError("Set TELEGRAM_BOT_TOKEN in project .env")
    bot = telebot.TeleBot(token, parse_mode="HTML")
    bot.set_my_commands(
        [
            telebot.types.BotCommand("start", "Показать помощь"),
            telebot.types.BotCommand("help", "Показать помощь"),
            telebot.types.BotCommand("status", "Сколько новых сообщений"),
            telebot.types.BotCommand("summarize", "Сделать выжимку новых сообщений"),
        ]
    )
    return bot


def ensure_db_exists() -> None:
    if not TELETHON_DB.exists():
        raise RuntimeError(
            f"База сообщений не найдена: {TELETHON_DB}. "
            "Убедись, что скрипт telethon собирает сообщения."
        )


def fetch_unsummarized_messages(
    char_budget: int = SUMMARY_CHAR_BUDGET,
) -> Tuple[Sequence[Tuple[int, int]], str]:
    """
    Вернуть список (id, chat_id) и текстовый блок для суммаризации.
    Ограничиваем общий объем char_budget, но стараемся захватить как можно больше новых сообщений.
    """
    ensure_db_exists()
    conn = sqlite3.connect(TELETHON_DB)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT id, chat_id, chat_title, sender, text, date
        FROM messages
        WHERE IFNULL(is_summarized, 0) = 0
        ORDER BY date ASC, id ASC
        """
    ).fetchall()
    conn.close()

    selected_keys: list[Tuple[int, int]] = []
    parts: list[str] = []
    used = 0
    for row in rows:
        line = f"[{row['chat_title']}] {row['sender']}: {row['text']}"
        if used + len(line) > char_budget and selected_keys:
            break
        selected_keys.append((row["id"], row["chat_id"]))
        parts.append(line)
        used += len(line) + 1

    return selected_keys, "\n".join(parts)


def mark_summarized(keys: Iterable[Tuple[int, int]]) -> None:
    keys_list = list(keys)
    if not keys_list:
        return
    ensure_db_exists()
    conn = sqlite3.connect(TELETHON_DB)
    conn.executemany(
        "UPDATE messages SET is_summarized = 1 WHERE id = ? AND chat_id = ?",
        keys_list,
    )
    conn.commit()
    conn.close()


def count_unsummarized() -> int:
    ensure_db_exists()
    conn = sqlite3.connect(TELETHON_DB)
    cursor = conn.execute(
        "SELECT COUNT(*) FROM messages WHERE IFNULL(is_summarized, 0) = 0"
    )
    (count,) = cursor.fetchone()
    conn.close()
    return int(count)


def build_summary_prompt(messages_block: str) -> str:
    return textwrap.dedent(
        f"""
        Суммаризируй обсуждение в русской речи, не более {SUMMARY_MAX_SENTENCES} предложений.
        Сохрани хронологию и упомяни ключевые участки и выводы.
        Источник сообщений (каждая строка: [чат] отправитель: текст):
        {messages_block}
        """
    ).strip()


def main() -> None:
    load_env()
    bot = build_bot()

    @bot.message_handler(commands=["start", "help"])
    def handle_start(message: telebot.types.Message) -> None:  # type: ignore[name-defined]
        reply = (
            "Привет! Этот бот делает выжимку новых сообщений из базы (telethon/messages.db).\n\n"
            "Доступные команды:\n"
            "/summarize — сделать выжимку по новым сообщениям\n"
            "/status — показать, сколько новых сообщений ждёт выжимки"
        )
        bot.reply_to(message, reply)

    @bot.message_handler(commands=["status"])
    def handle_status(message: telebot.types.Message) -> None:  # type: ignore[name-defined]
        try:
            pending = count_unsummarized()
            bot.reply_to(
                message, f"Новых сообщений для выжимки: {pending}"
            )
        except Exception as err:  # noqa: BLE001
            bot.reply_to(message, f"Не удалось получить статус: {err}")

    @bot.message_handler(commands=["summarize"])
    def handle_summarize(message: telebot.types.Message) -> None:  # type: ignore[name-defined]
        bot.send_chat_action(message.chat.id, "typing")
        try:
            keys, block = fetch_unsummarized_messages()
        except Exception as err:  # noqa: BLE001
            bot.reply_to(message, f"Не удалось прочитать базу: {err}")
            return

        if not keys or not block.strip():
            bot.reply_to(message, "Нет новых сообщений для выжимки.")
            return

        prompt = build_summary_prompt(block)
        try:
            summary = send_to_gigachat(prompt)
        except Exception as err:  # noqa: BLE001
            bot.reply_to(message, f"Не удалось получить суммаризацию: {err}")
            return

        try:
            mark_summarized(keys)
        except Exception as err:  # noqa: BLE001
            bot.reply_to(
                message,
                f"Выжимка получена, но не удалось пометить сообщения обработанными: {err}",
            )
            return

        bot.reply_to(message, summary)

    # Не отвечаем на остальные сообщения, чтобы бот молчал без команд.

    print("Bot is running... Press Ctrl+C to stop.")
    bot.infinity_polling()


if __name__ == "__main__":
    main()
