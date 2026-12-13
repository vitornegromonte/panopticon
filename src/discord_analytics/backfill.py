"""One-time backfill of channel history."""

from __future__ import annotations

import argparse
import logging
from datetime import UTC, datetime, timedelta

import discord

from .bot import build_intents, to_record
from .config import get_settings
from .db import MessageStore

log = logging.getLogger(__name__)


async def backfill(client: discord.Client, store: MessageStore, days: int) -> int:
    """Read recent history from every readable text channel. Return the count."""
    cutoff = datetime.now(UTC) - timedelta(days=days)
    total = 0
    for guild in client.guilds:
        me = guild.me
        if me is None:
            continue
        for channel in guild.text_channels:
            if not channel.permissions_for(me).read_message_history:
                continue
            log.info("Reading #%s in %s.", channel.name, guild.name)
            async for message in channel.history(limit=None, after=cutoff, oldest_first=True):
                if message.author.bot:
                    continue
                store.add(to_record(message))
                total += 1
    return total


def main() -> None:
    parser = argparse.ArgumentParser(description="Backfill Discord channel history.")
    parser.add_argument("--days", type=int, default=None, help="Days of history to read.")
    args = parser.parse_args()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = get_settings()
    if not settings.discord_token:
        raise SystemExit("DISCORD_TOKEN is not set.")
    days = args.days if args.days is not None else settings.backfill_days
    store = MessageStore(settings.database_path)
    client = discord.Client(intents=build_intents())

    @client.event
    async def on_ready() -> None:
        try:
            total = await backfill(client, store, days)
            log.info("Stored %d messages.", total)
        finally:
            store.close()
            await client.close()

    client.run(settings.discord_token)
