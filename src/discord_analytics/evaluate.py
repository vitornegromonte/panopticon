"""Score stored messages with an SLM. Run as a batch job."""

from __future__ import annotations

import argparse
import json
import logging
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from .config import get_settings
from .db import connect, init_db
from .judge import Judge, JudgeError, Rubric, VariableScore, load_rubric, prompt_hash
from .models import MessageRecord

log = logging.getLogger(__name__)

MAX_MESSAGES = 40
MIN_MESSAGES = 10


@dataclass(frozen=True, slots=True)
class UserBatch:
    """All stored messages for one member in the scoring window."""

    user_id: str
    name: str
    messages: list[MessageRecord]


def sample_messages(messages: list[MessageRecord], limit: int) -> list[MessageRecord]:
    """Pick evenly spaced messages to keep the prompt bounded."""
    if len(messages) <= limit:
        return list(messages)
    step = len(messages) / limit
    return [messages[int(index * step)] for index in range(limit)]


def load_batches(
    path: Path,
    window_start: int,
    window_end: int,
    min_messages: int,
) -> list[UserBatch]:
    """Load messages grouped by author."""
    with closing(connect(path)) as connection:
        rows = connection.execute(
            """
            SELECT id, guild_id, channel_id, channel_name, author_id, author_name,
                   content, created_at, reply_to_message_id, is_bot
            FROM messages
            WHERE created_at >= ? AND created_at < ? AND is_bot = 0
            ORDER BY author_id, created_at
            """,
            (window_start, window_end),
        ).fetchall()
    grouped: dict[str, list[MessageRecord]] = {}
    for row in rows:
        reply_id = row["reply_to_message_id"]
        record = MessageRecord(
            id=str(row["id"]),
            guild_id=str(row["guild_id"]),
            channel_id=str(row["channel_id"]),
            channel_name=str(row["channel_name"]),
            author_id=str(row["author_id"]),
            author_name=str(row["author_name"]),
            content=str(row["content"]),
            created_at=int(row["created_at"]),
            reply_to_message_id=str(reply_id) if reply_id is not None else None,
            is_bot=bool(row["is_bot"]),
        )
        grouped.setdefault(record.author_id, []).append(record)
    batches = [
        UserBatch(user_id=user_id, name=messages[-1].author_name, messages=messages)
        for user_id, messages in grouped.items()
        if len(messages) >= min_messages
    ]
    return sorted(batches, key=lambda batch: batch.user_id)


def store_scores(
    connection: sqlite3.Connection,
    user_id: str,
    window_start: int,
    window_end: int,
    scores: list[VariableScore],
    model: str,
    rubric_hash: str,
) -> None:
    """Write one batch. A second run for the same window replaces its rows."""
    created_at = int(datetime.now(UTC).timestamp() * 1000)
    for score in scores:
        connection.execute(
            """
            INSERT INTO evals (
                user_id, window_start, window_end, variable, score, rationale,
                evidence_ids, model, prompt_hash, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (user_id, window_start, variable, model, prompt_hash)
            DO UPDATE SET
                window_end = excluded.window_end,
                score = excluded.score,
                rationale = excluded.rationale,
                evidence_ids = excluded.evidence_ids,
                created_at = excluded.created_at
            """,
            (
                user_id,
                window_start,
                window_end,
                score.name,
                score.score,
                score.rationale,
                json.dumps(score.evidence),
                model,
                rubric_hash,
                created_at,
            ),
        )
    connection.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Score members with the configured SLM.")
    parser.add_argument("--days", type=int, default=7, help="Length of the scoring window.")
    parser.add_argument("--min-messages", type=int, default=MIN_MESSAGES)
    parser.add_argument("--limit-users", type=int, default=None)
    args = parser.parse_args()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = get_settings()
    init_db(settings.database_path)
    rubric: Rubric = load_rubric(settings.rubric_path)
    rubric_hash = prompt_hash(rubric)
    until = _day_start()
    since = until - timedelta(days=args.days)
    window_start = int(since.timestamp() * 1000)
    window_end = int(until.timestamp() * 1000)
    batches = load_batches(
        settings.database_path,
        window_start,
        window_end,
        args.min_messages,
    )
    if args.limit_users is not None:
        batches = batches[: args.limit_users]
    if not batches:
        log.info("No members with at least %d messages.", args.min_messages)
        return
    judge = Judge(
        settings.judge_base_url,
        settings.judge_model,
        settings.judge_api_key,
        settings.judge_timeout,
        settings.judge_max_tokens,
    )
    try:
        with closing(connect(settings.database_path)) as connection:
            for batch in batches:
                sampled = sample_messages(batch.messages, MAX_MESSAGES)
                log.info("Scoring %s with %d messages.", batch.name, len(sampled))
                try:
                    scores = judge.score(
                        rubric,
                        batch.name,
                        sampled,
                        window_start,
                        window_end,
                    )
                except JudgeError as error:
                    log.error("Skipped %s: %s", batch.name, error)
                    continue
                store_scores(
                    connection,
                    batch.user_id,
                    window_start,
                    window_end,
                    scores,
                    settings.judge_model,
                    rubric_hash,
                )
    finally:
        judge.close()
    log.info("Scored %d members.", len(batches))


def _day_start() -> datetime:
    now = datetime.now(UTC)
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


if __name__ == "__main__":
    main()
