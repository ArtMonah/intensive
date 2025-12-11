from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from flask import Flask, render_template

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR.parent / "telethon" / "messages.db"
LOCAL_TZ = timezone(timedelta(hours=11))  # GMT+11

app = Flask(__name__)


def _connect() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"messages.db not found at {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _parse_iso_to_local(iso_str: Optional[str]) -> Optional[datetime]:
    if not iso_str:
        return None
    try:
        dt = datetime.fromisoformat(iso_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(LOCAL_TZ)
    except Exception:
        return None


def _format_dt(dt: Optional[datetime]) -> str:
    if not dt:
        return "—"
    return dt.strftime("%Y-%m-%d %H:%M:%S %Z")


def get_stats() -> Dict[str, Any]:
    with _connect() as conn:
        total = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
        summarized = conn.execute(
            "SELECT COUNT(*) FROM messages WHERE IFNULL(is_summarized, 0) = 1"
        ).fetchone()[0]
        last_summary_row = conn.execute(
            """
            SELECT date FROM messages
            WHERE IFNULL(is_summarized, 0) = 1 AND date IS NOT NULL
            ORDER BY date DESC
            LIMIT 1
            """
        ).fetchone()
        last_summary = _parse_iso_to_local(last_summary_row[0]) if last_summary_row else None
    return {
        "total": total,
        "summarized": summarized,
        "unsummarized": total - summarized,
        "last_summary": _format_dt(last_summary),
    }


def get_messages() -> List[Dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT id, chat_id, chat_title, sender, text, date, IFNULL(is_summarized, 0) as is_summarized
            FROM messages
            ORDER BY date DESC, id DESC
            """
        ).fetchall()

    messages = []
    for row in rows:
        dt_local = _parse_iso_to_local(row["date"])
        messages.append(
            {
                "id": row["id"],
                "chat_id": row["chat_id"],
                "chat_title": row["chat_title"],
                "sender": row["sender"],
                "text": row["text"],
                "date_local": _format_dt(dt_local),
                "is_summarized": bool(row["is_summarized"]),
            }
        )
    return messages


@app.route("/")
def index():
    stats = get_stats()
    return render_template("index.html", stats=stats)


@app.route("/messages")
def messages():
    return render_template("messages.html", messages=get_messages())


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=8500)

