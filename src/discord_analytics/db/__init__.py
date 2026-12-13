"""SQLite storage for messages, mentions, and evaluation scores."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

from ..models import MessageRecord

SCHEMA_VERSION = 1


def connect(path: Path) -> sqlite3.Connection:
    """Open one SQLite connection with the project pragmas."""
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(path: Path) -> None:
    """Create or upgrade the schema to the current version."""
    schema_path = Path(__file__).with_name("schema.sql")
    with closing(connect(path)) as connection:
        row = connection.execute("PRAGMA user_version").fetchone()
        version = int(row[0]) if row is not None else 0
        if version > SCHEMA_VERSION:
            raise RuntimeError(
                f"Database schema version {version} is newer than "
                f"supported version {SCHEMA_VERSION}."
            )
        if version < SCHEMA_VERSION:
            connection.executescript(schema_path.read_text(encoding="utf-8"))
            connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            connection.commit()


class MessageStore:
    """Write messages and mentions as the bot receives them."""

    def __init__(self, path: Path) -> None:
        init_db(path)
        self._connection = connect(path)

    def add(self, record: MessageRecord) -> None:
        """Insert one message. Ignore duplicates from backfills and reconnects."""
        self._connection.execute(
            """
            INSERT OR IGNORE INTO messages (
                id, guild_id, channel_id, channel_name, author_id, author_name,
                content, created_at, reply_to_message_id, is_bot
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.id,
                record.guild_id,
                record.channel_id,
                record.channel_name,
                record.author_id,
                record.author_name,
                record.content,
                record.created_at,
                record.reply_to_message_id,
                int(record.is_bot),
            ),
        )
        for mentioned_user_id in record.mentions:
            if mentioned_user_id == record.author_id:
                continue
            self._connection.execute(
                "INSERT OR IGNORE INTO mentions (message_id, mentioned_user_id) VALUES (?, ?)",
                (record.id, mentioned_user_id),
            )
        self._connection.commit()

    def close(self) -> None:
        self._connection.close()


def delete_user_data(connection: sqlite3.Connection, user_id: str) -> dict[str, int]:
    """Delete all rows for one user. Return the number of deleted rows."""
    messages = _count(connection, "SELECT COUNT(*) FROM messages WHERE author_id = ?", user_id)
    mentions = _count(
        connection, "SELECT COUNT(*) FROM mentions WHERE mentioned_user_id = ?", user_id
    )
    evals = _count(connection, "SELECT COUNT(*) FROM evals WHERE user_id = ?", user_id)
    connection.execute(
        "DELETE FROM mentions WHERE mentioned_user_id = ? "
        "OR message_id IN (SELECT id FROM messages WHERE author_id = ?)",
        (user_id, user_id),
    )
    connection.execute("DELETE FROM evals WHERE user_id = ?", (user_id,))
    connection.execute("DELETE FROM messages WHERE author_id = ?", (user_id,))
    connection.commit()
    return {"messages": messages, "mentions": mentions, "evals": evals}


def _count(connection: sqlite3.Connection, query: str, user_id: str) -> int:
    row = connection.execute(query, (user_id,)).fetchone()
    return int(row[0]) if row is not None else 0


__all__ = ["MessageStore", "connect", "delete_user_data", "init_db"]
