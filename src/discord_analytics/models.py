"""Domain records shared by the collector and the evaluation pipeline."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MessageRecord:
    """One Discord message, as stored in SQLite."""

    id: str
    guild_id: str
    channel_id: str
    channel_name: str
    author_id: str
    author_name: str
    content: str
    created_at: int
    reply_to_message_id: str | None = None
    is_bot: bool = False
    mentions: tuple[str, ...] = ()
