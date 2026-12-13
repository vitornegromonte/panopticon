from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from discord_analytics.db import MessageStore, init_db
from discord_analytics.models import MessageRecord
from discord_analytics.services import AnalyticsService


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    path = tmp_path / "test.sqlite3"
    init_db(path)
    return path


@pytest.fixture
def store(db_path: Path) -> Iterator[MessageStore]:
    message_store = MessageStore(db_path)
    yield message_store
    message_store.close()


@pytest.fixture
def service(db_path: Path) -> AnalyticsService:
    return AnalyticsService(db_path)


@pytest.fixture
def make_message() -> Callable[..., MessageRecord]:
    def make(
        message_id: str = "m1",
        author_id: str = "u1",
        author_name: str = "Alice",
        content: str = "hello",
        created_at: int = 1_700_000_000_000,
        channel_id: str = "c1",
        channel_name: str = "general",
        reply_to_message_id: str | None = None,
        mentions: tuple[str, ...] = (),
    ) -> MessageRecord:
        return MessageRecord(
            id=message_id,
            guild_id="g1",
            channel_id=channel_id,
            channel_name=channel_name,
            author_id=author_id,
            author_name=author_name,
            content=content,
            created_at=created_at,
            reply_to_message_id=reply_to_message_id,
            mentions=mentions,
        )

    return make


@pytest.fixture
def ms_ago() -> Callable[[float], int]:
    now = datetime.now(UTC)

    def convert(days: float) -> int:
        return int((now - timedelta(days=days)).timestamp() * 1000)

    return convert
