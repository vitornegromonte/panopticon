"""Read models for the dashboard API."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

from .db import connect, delete_user_data
from .graph import CollaborationReport, analyze
from .schemas import (
    ChannelCount,
    Collaboration,
    DailyCount,
    EvalHealth,
    Evidence,
    HeatmapCell,
    MemberDetail,
    Network,
    NetworkEdge,
    NetworkNode,
    Overview,
    Score,
    ScorePoint,
    Totals,
    UserCount,
)

TOP_LIMIT = 10
SNIPPET_LIMIT = 240


class AnalyticsService:
    """Query stored messages and scores."""

    def __init__(self, database_path: Path) -> None:
        self._path = database_path

    def overview(self, days: int) -> Overview:
        """Return server totals, daily counts, top users, channels, and hours."""
        cutoff = _cutoff_ms(days)
        with closing(connect(self._path)) as connection:
            totals = connection.execute(
                """
                SELECT COUNT(*) AS total,
                       COUNT(DISTINCT author_id) AS users,
                       COUNT(DISTINCT channel_id) AS channels,
                       AVG(LENGTH(content)) AS avg_length
                FROM messages
                WHERE created_at >= ? AND is_bot = 0
                """,
                (cutoff,),
            ).fetchone()
            daily_rows = connection.execute(
                """
                SELECT date(created_at / 1000, 'unixepoch') AS day, COUNT(*) AS count
                FROM messages
                WHERE created_at >= ? AND is_bot = 0
                GROUP BY day
                ORDER BY day
                """,
                (cutoff,),
            ).fetchall()
            user_rows = connection.execute(
                """
                SELECT author_id, COUNT(*) AS count,
                       (SELECT author_name FROM messages AS newer
                        WHERE newer.author_id = messages.author_id
                        ORDER BY newer.created_at DESC LIMIT 1) AS name
                FROM messages
                WHERE created_at >= ? AND is_bot = 0
                GROUP BY author_id
                ORDER BY count DESC
                LIMIT ?
                """,
                (cutoff, TOP_LIMIT),
            ).fetchall()
            channel_rows = connection.execute(
                """
                SELECT channel_id, COUNT(*) AS count,
                       (SELECT channel_name FROM messages AS newer
                        WHERE newer.channel_id = messages.channel_id
                        ORDER BY newer.created_at DESC LIMIT 1) AS name
                FROM messages
                WHERE created_at >= ? AND is_bot = 0
                GROUP BY channel_id
                ORDER BY count DESC
                LIMIT ?
                """,
                (cutoff, TOP_LIMIT),
            ).fetchall()
            hourly_rows = connection.execute(
                """
                SELECT CAST(strftime('%w', created_at / 1000, 'unixepoch') AS INTEGER) AS weekday,
                       CAST(strftime('%H', created_at / 1000, 'unixepoch') AS INTEGER) AS hour,
                       COUNT(*) AS count
                FROM messages
                WHERE created_at >= ? AND is_bot = 0
                GROUP BY weekday, hour
                ORDER BY weekday, hour
                """,
                (cutoff,),
            ).fetchall()

        daily_counts = {str(row["day"]): int(row["count"]) for row in daily_rows}
        previous_cutoff = _cutoff_ms(days * 2)
        with closing(connect(self._path)) as connection:
            previous = _window_totals(connection, previous_cutoff, cutoff)
            previous_rows = connection.execute(
                """
                SELECT date(created_at / 1000, 'unixepoch') AS day, COUNT(*) AS count
                FROM messages
                WHERE created_at >= ? AND created_at < ? AND is_bot = 0
                GROUP BY day
                """,
                (previous_cutoff, cutoff),
            ).fetchall()
        previous_counts = {str(row["day"]): int(row["count"]) for row in previous_rows}
        return Overview(
            days=days,
            total_messages=int(totals["total"]) if totals is not None else 0,
            active_users=int(totals["users"]) if totals is not None else 0,
            active_channels=int(totals["channels"]) if totals is not None else 0,
            avg_length=float(totals["avg_length"] or 0.0) if totals is not None else 0.0,
            previous=previous,
            daily=[
                DailyCount(date=day, count=daily_counts.get(day, 0)) for day in _day_range(days)
            ],
            previous_daily=[
                DailyCount(date=day, count=previous_counts.get(day, 0))
                for day in _day_range(days, offset=days)
            ],
            top_users=[
                UserCount(
                    user_id=str(row["author_id"]),
                    name=str(row["name"]),
                    count=int(row["count"]),
                )
                for row in user_rows
            ],
            top_channels=[
                ChannelCount(
                    channel_id=str(row["channel_id"]),
                    name=str(row["name"]),
                    count=int(row["count"]),
                )
                for row in channel_rows
            ],
            hourly=[
                HeatmapCell(
                    weekday=int(row["weekday"]),
                    hour=int(row["hour"]),
                    count=int(row["count"]),
                )
                for row in hourly_rows
            ],
        )

    def member(self, user_id: str, days: int) -> MemberDetail | None:
        """Return one member profile. Return None when the member is unknown."""
        cutoff = _cutoff_ms(days)
        with closing(connect(self._path)) as connection:
            name_row = connection.execute(
                """
                SELECT author_name FROM messages
                WHERE author_id = ?
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (user_id,),
            ).fetchone()
            if name_row is None:
                return None
            total_row = connection.execute(
                """
                SELECT COUNT(*) AS total FROM messages
                WHERE author_id = ? AND created_at >= ?
                """,
                (user_id, cutoff),
            ).fetchone()
            daily_rows = connection.execute(
                """
                SELECT date(created_at / 1000, 'unixepoch') AS day, COUNT(*) AS count
                FROM messages
                WHERE author_id = ? AND created_at >= ?
                GROUP BY day
                ORDER BY day
                """,
                (user_id, cutoff),
            ).fetchall()
            channel_rows = connection.execute(
                """
                SELECT channel_id, COUNT(*) AS count,
                       (SELECT channel_name FROM messages AS newer
                        WHERE newer.channel_id = messages.channel_id
                        ORDER BY newer.created_at DESC LIMIT 1) AS name
                FROM messages
                WHERE author_id = ? AND created_at >= ?
                GROUP BY channel_id
                ORDER BY count DESC
                LIMIT ?
                """,
                (user_id, cutoff, TOP_LIMIT),
            ).fetchall()
            scores = self._scores(connection, user_id)

        report = self._collaboration(days)
        stat = report.nodes.get(user_id)
        daily_counts = {str(row["day"]): int(row["count"]) for row in daily_rows}
        return MemberDetail(
            user_id=user_id,
            name=str(name_row["author_name"]),
            total_messages=int(total_row["total"]) if total_row is not None else 0,
            daily=[
                DailyCount(date=day, count=daily_counts.get(day, 0)) for day in _day_range(days)
            ],
            channels=[
                ChannelCount(
                    channel_id=str(row["channel_id"]),
                    name=str(row["name"]),
                    count=int(row["count"]),
                )
                for row in channel_rows
            ],
            collaboration=Collaboration(
                collaborators=stat.collaborators if stat else 0,
                replies_sent=stat.replies_sent if stat else 0,
                replies_received=stat.replies_received if stat else 0,
                mentions_sent=stat.mentions_sent if stat else 0,
                mentions_received=stat.mentions_received if stat else 0,
                reciprocity=stat.reciprocity if stat else 0.0,
                betweenness=stat.betweenness if stat else 0.0,
            ),
            scores=scores,
        )

    def score_history(self, user_id: str) -> list[ScorePoint]:
        """Return every stored score for one member, oldest window first."""
        with closing(connect(self._path)) as connection:
            rows = connection.execute(
                """
                SELECT variable, score, window_start, window_end, model
                FROM evals
                WHERE user_id = ?
                ORDER BY window_end ASC, variable ASC, created_at ASC
                """,
                (user_id,),
            ).fetchall()
        return [
            ScorePoint(
                variable=str(row["variable"]),
                score=int(row["score"]),
                window_start=int(row["window_start"]),
                window_end=int(row["window_end"]),
                model=str(row["model"]),
            )
            for row in rows
        ]

    def network(self, days: int) -> Network:
        """Return the collaboration graph for the dashboard."""
        cutoff = _cutoff_ms(days)
        report = self._collaboration(days)
        with closing(connect(self._path)) as connection:
            rows = connection.execute(
                """
                SELECT author_id, COUNT(*) AS count,
                       (SELECT author_name FROM messages AS newer
                        WHERE newer.author_id = messages.author_id
                        ORDER BY newer.created_at DESC LIMIT 1) AS name
                FROM messages
                WHERE created_at >= ? AND is_bot = 0
                GROUP BY author_id
                """,
                (cutoff,),
            ).fetchall()

        nodes = [
            NetworkNode(
                id=str(row["author_id"]),
                name=str(row["name"]),
                messages=int(row["count"]),
                collaborators=(
                    report.nodes[str(row["author_id"])].collaborators
                    if str(row["author_id"]) in report.nodes
                    else 0
                ),
                betweenness=(
                    report.nodes[str(row["author_id"])].betweenness
                    if str(row["author_id"]) in report.nodes
                    else 0.0
                ),
            )
            for row in rows
        ]
        known = {node.id for node in nodes}
        for user_id, stat in report.nodes.items():
            if user_id not in known:
                nodes.append(
                    NetworkNode(
                        id=user_id,
                        name=user_id,
                        messages=0,
                        collaborators=stat.collaborators,
                        betweenness=stat.betweenness,
                    )
                )
        return Network(
            days=days,
            nodes=nodes,
            edges=[
                NetworkEdge(
                    source=edge.source,
                    target=edge.target,
                    weight=edge.weight,
                    replies=edge.replies,
                    mentions=edge.mentions,
                )
                for edge in report.edges
            ],
        )

    def eval_health(self) -> EvalHealth:
        """Return the most recent evaluation batch summary."""
        with closing(connect(self._path)) as connection:
            row = connection.execute(
                """
                SELECT model, prompt_hash, COUNT(*) AS scores,
                       COUNT(DISTINCT user_id) AS users, MAX(created_at) AS last_run
                FROM evals
                GROUP BY model, prompt_hash
                ORDER BY last_run DESC
                LIMIT 1
                """
            ).fetchone()
        if row is None:
            return EvalHealth()
        last_run = row["last_run"]
        return EvalHealth(
            model=str(row["model"]),
            prompt_hash=str(row["prompt_hash"]),
            scores=int(row["scores"]),
            users=int(row["users"]),
            last_run=int(last_run) if last_run is not None else None,
        )

    def delete_user(self, user_id: str) -> dict[str, int]:
        """Delete all stored data for one user."""
        with closing(connect(self._path)) as connection:
            return delete_user_data(connection, user_id)

    def _collaboration(self, days: int) -> CollaborationReport:
        cutoff = _cutoff_ms(days)
        with closing(connect(self._path)) as connection:
            replies = [
                (str(row["source"]), str(row["target"]))
                for row in connection.execute(
                    """
                    SELECT source.author_id AS source, target.author_id AS target
                    FROM messages AS source
                    JOIN messages AS target ON target.id = source.reply_to_message_id
                    WHERE source.created_at >= ? AND source.author_id != target.author_id
                    """,
                    (cutoff,),
                )
            ]
            mentions = [
                (str(row["source"]), str(row["target"]))
                for row in connection.execute(
                    """
                    SELECT source.author_id AS source, mention.mentioned_user_id AS target
                    FROM mentions AS mention
                    JOIN messages AS source ON source.id = mention.message_id
                    WHERE source.created_at >= ? AND source.author_id != mention.mentioned_user_id
                    """,
                    (cutoff,),
                )
            ]
        return analyze(replies, mentions)

    def _scores(self, connection: sqlite3.Connection, user_id: str) -> list[Score]:
        rows = connection.execute(
            """
            SELECT variable, score, rationale, evidence_ids, window_start, window_end, model
            FROM evals
            WHERE user_id = ?
            ORDER BY window_end DESC, created_at DESC
            """,
            (user_id,),
        ).fetchall()
        latest: dict[str, sqlite3.Row] = {}
        for row in rows:
            latest.setdefault(str(row["variable"]), row)
        scores: list[Score] = []
        for variable in sorted(latest):
            row = latest[variable]
            evidence_ids = _parse_ids(str(row["evidence_ids"]))
            scores.append(
                Score(
                    variable=variable,
                    score=int(row["score"]),
                    rationale=str(row["rationale"]),
                    window_start=int(row["window_start"]),
                    window_end=int(row["window_end"]),
                    model=str(row["model"]),
                    evidence=self._evidence(connection, evidence_ids),
                )
            )
        return scores

    def _evidence(self, connection: sqlite3.Connection, message_ids: list[str]) -> list[Evidence]:
        if not message_ids:
            return []
        placeholders = ", ".join("?" for _ in message_ids)
        rows = connection.execute(
            f"""
            SELECT id, channel_name, created_at, content FROM messages
            WHERE id IN ({placeholders})
            """,
            message_ids,
        ).fetchall()
        by_id = {str(row["id"]): row for row in rows}
        evidence: list[Evidence] = []
        for message_id in message_ids:
            row = by_id.get(message_id)
            if row is None:
                continue
            evidence.append(
                Evidence(
                    message_id=message_id,
                    channel_name=str(row["channel_name"]),
                    created_at=int(row["created_at"]),
                    snippet=str(row["content"])[:SNIPPET_LIMIT],
                )
            )
        return evidence


def _window_totals(connection: sqlite3.Connection, start: int, end: int) -> Totals:
    row = connection.execute(
        """
        SELECT COUNT(*) AS messages,
               COUNT(DISTINCT author_id) AS users,
               COUNT(DISTINCT channel_id) AS channels
        FROM messages
        WHERE created_at >= ? AND created_at < ? AND is_bot = 0
        """,
        (start, end),
    ).fetchone()
    return Totals(
        messages=int(row["messages"]),
        active_users=int(row["users"]),
        active_channels=int(row["channels"]),
    )


def _cutoff_ms(days: int) -> int:
    cutoff = datetime.now(UTC) - timedelta(days=days)
    return int(cutoff.timestamp() * 1000)


def _day_range(days: int, offset: int = 0) -> list[str]:
    """Return `days` consecutive UTC dates ending `offset` days before today."""
    end = datetime.now(UTC).date() - timedelta(days=offset)
    return [(end - timedelta(days=days - 1 - index)).isoformat() for index in range(days)]


def _parse_ids(raw: str) -> list[str]:
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        return []
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]
