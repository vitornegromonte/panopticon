"""Discord client that stores new messages in SQLite."""

from __future__ import annotations

import logging

import discord

from .config import Settings
from .db import MessageStore
from .models import MessageRecord

log = logging.getLogger(__name__)


def build_intents() -> discord.Intents:
    """Enable the guild and message content intents."""
    intents = discord.Intents.default()
    intents.message_content = True
    return intents


def to_record(message: discord.Message) -> MessageRecord:
    """Convert one Discord message to the stored record."""
    guild = message.guild
    if guild is None:
        raise ValueError("Direct messages are not stored.")
    reply_to = None
    if message.reference is not None and message.reference.message_id is not None:
        reply_to = str(message.reference.message_id)
    return MessageRecord(
        id=str(message.id),
        guild_id=str(guild.id),
        channel_id=str(message.channel.id),
        channel_name=getattr(message.channel, "name", str(message.channel.id)),
        author_id=str(message.author.id),
        author_name=message.author.display_name,
        content=message.content,
        created_at=int(message.created_at.timestamp() * 1000),
        reply_to_message_id=reply_to,
        is_bot=message.author.bot,
        mentions=tuple(str(user.id) for user in message.mentions if not user.bot),
    )


class AnalyticsBot(discord.Client):
    """Store messages as they arrive."""

    def __init__(self, store: MessageStore) -> None:
        super().__init__(intents=build_intents())
        self._store = store

    async def on_ready(self) -> None:
        log.info("Logged in as %s.", self.user)

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or message.guild is None:
            return
        try:
            self._store.add(to_record(message))
        except Exception:
            log.exception("Could not store message %s.", message.id)

    async def close(self) -> None:
        self._store.close()
        await super().close()


def create_bot(settings: Settings) -> AnalyticsBot:
    """Build the client and open its database connection."""
    return AnalyticsBot(MessageStore(settings.database_path))
