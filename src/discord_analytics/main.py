"""Start the Discord bot and the dashboard on one asyncio loop."""

from __future__ import annotations

import asyncio
import logging

import uvicorn

from .api import create_app
from .bot import create_bot
from .config import get_settings
from .db import init_db

log = logging.getLogger(__name__)


def run() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = get_settings()
    if not settings.discord_token:
        raise SystemExit("DISCORD_TOKEN is not set.")
    init_db(settings.database_path)
    bot = create_bot(settings)
    server = uvicorn.Server(
        uvicorn.Config(
            create_app(),
            host=settings.dashboard_host,
            port=settings.dashboard_port,
            log_level="info",
        )
    )
    log.info("Dashboard: http://%s:%d", settings.dashboard_host, settings.dashboard_port)

    async def serve() -> None:
        async with asyncio.TaskGroup() as group:
            group.create_task(bot.start(settings.discord_token), name="discord")
            group.create_task(server.serve(), name="dashboard")

    try:
        asyncio.run(serve())
    except KeyboardInterrupt:
        log.info("Stopped.")


if __name__ == "__main__":
    run()
