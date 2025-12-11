"""
Configuration for the Telegram client.

Environment-driven to avoid committing secrets. Set variables in `.env`:
- TELETHON_API_ID (int)
- TELETHON_API_HASH (str)
- TELETHON_SESSION_NAME (optional, defaults to "telethon_session")
- TELETHON_TARGET_CHAT_TITLE (optional)
- TELETHON_TARGET_CHAT_ID (optional int)
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=PROJECT_ROOT / ".env")
load_dotenv()


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Переменная окружения {name} не задана")
    return value


def _optional_int(name: str) -> Optional[int]:
    value = os.getenv(name)
    if value in (None, ""):
        return None
    try:
        return int(value)
    except ValueError as exc:  # noqa: B904
        raise RuntimeError(f"{name} должно быть целым числом") from exc


# Telegram API credentials
_api_id_value = _require_env("TELETHON_API_ID")
try:
    api_id: int = int(_api_id_value)
except ValueError as exc:  # noqa: B904
    raise RuntimeError("TELETHON_API_ID должно быть целым числом") from exc
api_hash: str = _require_env("TELETHON_API_HASH")

# Session file name (will be created locally)
session_name: str = os.getenv("TELETHON_SESSION_NAME", "telethon_session")

# Optional: specify chat title to auto-select for history fetch.
# Leave empty to automatically pick the first dialog from your list.
target_chat_title: str = os.getenv("TELETHON_TARGET_CHAT_TITLE", "")

# Optional: specify chat id to auto-select and filter events strictly by id.
# If set, this has priority over target_chat_title.
target_chat_id: Optional[int] = _optional_int("TELETHON_TARGET_CHAT_ID")
