from contextlib import closing

from discord_analytics.db import connect, delete_user_data


def test_store_ignores_duplicate_messages(store, make_message, db_path):
    record = make_message(mentions=("u2",))
    store.add(record)
    store.add(record)
    with closing(connect(db_path)) as connection:
        messages = connection.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
        mentions = connection.execute("SELECT COUNT(*) FROM mentions").fetchone()[0]
    assert messages == 1
    assert mentions == 1


def test_delete_user_removes_all_user_data(store, make_message, db_path):
    store.add(make_message(message_id="a1", author_id="alice", mentions=("bob",)))
    store.add(make_message(message_id="b1", author_id="bob", mentions=("alice",)))
    with closing(connect(db_path)) as connection:
        connection.execute(
            """
            INSERT INTO evals (
                user_id, window_start, window_end, variable, score, rationale,
                evidence_ids, model, prompt_hash, created_at
            ) VALUES ('alice', 0, 1, 'collaboration', 3, '', '[]', 'test', 'hash', 0)
            """
        )
        connection.commit()
        counts = delete_user_data(connection, "alice")
        remaining_authors = [
            row["author_id"]
            for row in connection.execute("SELECT author_id FROM messages ORDER BY id")
        ]
        remaining_mentions = connection.execute("SELECT COUNT(*) FROM mentions").fetchone()[0]
        remaining_evals = connection.execute("SELECT COUNT(*) FROM evals").fetchone()[0]
    assert counts == {"messages": 1, "mentions": 1, "evals": 1}
    assert remaining_authors == ["bob"]
    assert remaining_mentions == 0
    assert remaining_evals == 0


def test_schema_version_is_current(db_path):
    with closing(connect(db_path)) as connection:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
    assert version == 1
