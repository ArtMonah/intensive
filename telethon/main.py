import asyncio
import logging
from typing import Optional

from telethon import TelegramClient, events, errors
from telethon.tl.types import Message, User

import config
from db import init_db, save_message


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("telethon-app")


async def connect_client() -> TelegramClient:
    """Create and connect a Telethon client with basic retry logic."""
    client = TelegramClient(config.session_name, config.api_id, config.api_hash)

    attempt = 0
    while True:
        try:
            attempt += 1
            logger.info("Connecting to Telegram (attempt %s)...", attempt)
            await client.connect()

            # Ensure authorized
            if not await client.is_user_authorized():
                logger.info(
                    "Client not authorized. Starting interactive login (a code will be sent to your Telegram)."
                )
                # Telethon will prompt for phone/code/password in the terminal.
                await client.start()
                if not await client.is_user_authorized():
                    raise RuntimeError("Authorization failed. Please retry.")

            logger.info("Connected to Telegram.")
            return client
        except (errors.FloodWaitError, errors.AuthKeyUnregisteredError) as err:
            raise  # fatal, do not retry
        except Exception as err:  # noqa: BLE001
            logger.warning("Connect failed: %s", err, exc_info=True)
            await asyncio.sleep(min(5 * attempt, 30))


async def list_dialogs(client: TelegramClient) -> list:
    """Return dialogs and log them."""
    dialogs = []
    async for dialog in client.iter_dialogs():
        dialogs.append(dialog)
        logger.info("Dialog: %s (id=%s)", dialog.name, dialog.id)
    return dialogs


def _extract_sender_name(sender) -> Optional[str]:
    """Derive a readable sender name/username from Telethon entity."""
    if not sender:
        return None
    return (
        getattr(sender, "username", None)
        or getattr(sender, "first_name", None)
        or getattr(sender, "last_name", None)
    )


async def fetch_last_messages(
    client: TelegramClient, chat, limit: int = 100, bot_id: int | None = None, self_id: int | None = None
) -> list[Message]:
    """Fetch the latest N messages from the given chat and store them."""
    logger.info("Fetching last %s messages from chat %s", limit, chat.id)
    messages = []
    async for msg in client.iter_messages(chat, limit=limit):
        sender_entity = await msg.get_sender()
        sender_name = _extract_sender_name(sender_entity)
        messages.append(msg)
        await persist_message(msg, self_id or 0, bot_id or 0, sender_name=sender_name)
    logger.info("Fetched %s messages from %s", len(messages), chat.id)
    return messages


async def persist_message(
    msg: Message, self_id: int, bot_id: int, sender_name: Optional[str] = None
) -> None:
    """Save a Telethon Message to SQLite.

    For channels, `get_sender()` may be empty; we fall back to the chat title/username.
    """
    chat = await msg.get_chat()
    chat_title: Optional[str] = (
        getattr(chat, "title", None)
        or getattr(chat, "username", None)
        or str(chat.id)
    )

    if sender_name is None:
        try:
            sender = await msg.get_sender()
            sender_name = _extract_sender_name(sender)
        except Exception:  # noqa: BLE001
            sender_name = None
    if not sender_name:
        sender_name = chat_title

    # Помечаем сообщения, отправленные целевым ботом, как уже суммаризованные.
    sender_id = getattr(msg, "sender_id", None)
    is_bot = sender_id is not None and bot_id and sender_id == bot_id

    # Фильтруем служебные команды, чтобы не попадали в выжимку.
    text_lower = (msg.message or "").strip().lower()
    is_command = text_lower in ("/start", "/help", "/status", "/summarize")

    is_summarized = 1 if (is_bot or is_command) else 0

    text = msg.message or ""
    await save_message(
        message_id=msg.id,
        chat_id=msg.chat_id,
        chat_title=chat_title,
        sender=sender_name,
        text=text,
        date=msg.date.isoformat() if msg.date else "",
        is_summarized=is_summarized,
    )


def pick_chat(dialogs, preferred_title: str, preferred_id: Optional[int]):
    """Pick a chat either by preferred id/title or fail fast."""
    if preferred_id is not None:
        for dlg in dialogs:
            if dlg.id == preferred_id:
                return dlg
        logger.error("Preferred chat id '%s' не найден в списке диалогов", preferred_id)
        return None

    if preferred_title:
        target_cf = preferred_title.casefold()
        for dlg in dialogs:
            dialog_candidates = [
                getattr(dlg, "name", None),
                getattr(dlg.entity, "title", None),
                getattr(dlg.entity, "username", None),
            ]
            if any(val and val.casefold() == target_cf for val in dialog_candidates):
                return dlg
        logger.error("Preferred chat '%s' не найден в списке диалогов", preferred_title)
        return None

    return dialogs[0] if dialogs else None


def short_preview(text: str, width: int = 80) -> str:
    text = text.replace("\n", " ")
    return text if len(text) <= width else text[: width - 3] + "..."


async def main() -> None:
    await init_db()
    client = await connect_client()
    me = await client.get_me()
    self_id = me.id if me else 0

    target_chat_id = getattr(config, "target_chat_id", None)

    def _matches_target(chat_id: int, chat_title: str, username: Optional[str]) -> bool:
        """Сравнивает название/username чата с config.target_chat_title без учета регистра."""
        if target_chat_id is not None:
            return chat_id == target_chat_id
        if not config.target_chat_title:
            return True
        target_cf = config.target_chat_title.casefold()
        candidates = [chat_title, username]
        return any(val and val.casefold() == target_cf for val in candidates)

    @client.on(events.NewMessage)
    async def handler(event):  # type: ignore[unused-ignore]
        msg: Message = event.message
        chat = await event.get_chat()
        title = (
            getattr(chat, "title", None)
            or getattr(chat, "username", None)
            or getattr(chat, "first_name", None)
            or getattr(chat, "last_name", None)
            or str(chat.id)
        )
        alt_username = getattr(chat, "username", None)

        # If a target chat title is configured, skip messages from other chats.
        if not _matches_target(msg.chat_id, title, alt_username):
            return

        sender_entity: Optional[User] = None
        try:
            sender_entity = await msg.get_sender()
        except Exception:
            sender_entity = None
        sender_resolved = _extract_sender_name(sender_entity) or title

        await persist_message(msg, self_id, target_chat_id or 0, sender_resolved)
        preview = short_preview(msg.message or "")
        print(f"[{title}] {sender_resolved}: {preview}")

    try:
        dialogs = await list_dialogs(client)
        if not dialogs:
            logger.warning("No dialogs available.")
            return

        chat = pick_chat(dialogs, config.target_chat_title, target_chat_id)
        if not chat:
            logger.error("Целевой чат не найден — завершаю.")
            return
        logger.info("Selected chat: %s (%s)", chat.name, chat.id)
        await fetch_last_messages(client, chat, limit=100, bot_id=target_chat_id, self_id=self_id)

        logger.info("Starting live listener (Ctrl+C to stop)...")
        await client.run_until_disconnected()
    except KeyboardInterrupt:
        logger.info("Interrupted by user.")
    finally:
        await client.disconnect()
        logger.info("Client disconnected.")


if __name__ == "__main__":
    asyncio.run(main())

