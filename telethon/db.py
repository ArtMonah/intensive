import asyncio
import logging
from typing import Optional

import aiosqlite

# SQLite helpers
DATABASE_PATH = "messages.db"


async def init_db() -> None:
    """Create the messages table if it does not exist."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER NOT NULL,
                chat_id INTEGER NOT NULL,
                chat_title TEXT,
                sender TEXT,
                text TEXT,
                date TEXT,
                is_summarized INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (id, chat_id)
            )
            """
        )
        # Backfill schema for existing databases that may miss new columns.
        await _ensure_chat_title_column(db)
        await _ensure_is_summarized_column(db)
        await db.commit()
    logging.info("Database initialized at %s", DATABASE_PATH)


async def _ensure_chat_title_column(db: aiosqlite.Connection) -> None:
    """Add chat_title column if it is missing (for existing DB files)."""
    async with db.execute("PRAGMA table_info(messages)") as cursor:
        columns = [row[1] for row in await cursor.fetchall()]
    if "chat_title" not in columns:
        await db.execute("ALTER TABLE messages ADD COLUMN chat_title TEXT")
        logging.info("Added missing column chat_title to messages table")


async def _ensure_is_summarized_column(db: aiosqlite.Connection) -> None:
    """Add is_summarized column if it is missing (for existing DB files)."""
    async with db.execute("PRAGMA table_info(messages)") as cursor:
        columns = [row[1] for row in await cursor.fetchall()]
    if "is_summarized" not in columns:
        await db.execute(
            "ALTER TABLE messages ADD COLUMN is_summarized INTEGER NOT NULL DEFAULT 0"
        )
        logging.info("Added missing column is_summarized to messages table")


async def save_message(
    message_id: int,
    chat_id: int,
    chat_title: Optional[str],
    sender: Optional[str],
    text: str,
    date: str,
    is_summarized: int = 0,
) -> None:
    """
    Insert a message into the database if it is not a duplicate.

    Deduplication is done on the composite key (id, chat_id).
    """
    async with aiosqlite.connect(DATABASE_PATH) as db:
        # Check for duplicates
        async with db.execute(
            "SELECT 1 FROM messages WHERE id = ? AND chat_id = ? LIMIT 1",
            (message_id, chat_id),
        ) as cursor:
            exists = await cursor.fetchone()

        if exists:
            logging.debug(
                "Message %s in chat %s already stored, skipping", message_id, chat_id
            )
            return

        await db.execute(
            """
            INSERT INTO messages (id, chat_id, chat_title, sender, text, date, is_summarized)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (message_id, chat_id, chat_title, sender, text, date, is_summarized),
        )
        await db.commit()
        logging.debug(
            "Stored message %s from chat %s (sender=%s)", message_id, chat_id, sender
        )


# Convenience runner for manual testing
if __name__ == "__main__":
    asyncio.run(init_db())

