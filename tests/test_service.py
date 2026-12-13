from contextlib import closing

from discord_analytics.db import connect


def test_overview_counts_only_the_window(store, service, make_message, ms_ago):
    store.add(make_message(message_id="m1", created_at=ms_ago(1)))
    store.add(
        make_message(
            message_id="m2",
            author_id="u2",
            author_name="Bob",
            channel_id="c2",
            channel_name="random",
            created_at=ms_ago(2),
        )
    )
    store.add(make_message(message_id="m3", created_at=ms_ago(10)))
    overview = service.overview(7)
    assert overview.total_messages == 2
    assert overview.active_users == 2
    assert overview.active_channels == 2
    assert len(overview.daily) == 7
    assert sum(day.count for day in overview.daily) == 2
    assert overview.top_users[0].name == "Alice"
    assert overview.top_channels[0].name == "general"
    assert overview.top_users[0].count == 1


def test_member_returns_none_for_unknown_user(service):
    assert service.member("nobody", 7) is None


def test_member_returns_scores_with_evidence(store, service, make_message, ms_ago, db_path):
    store.add(
        make_message(
            message_id="m1",
            author_id="alice",
            author_name="Alice",
            content="I can help with that.",
            created_at=ms_ago(1),
        )
    )
    with closing(connect(db_path)) as connection:
        connection.execute(
            """
            INSERT INTO evals (
                user_id, window_start, window_end, variable, score, rationale,
                evidence_ids, model, prompt_hash, created_at
            ) VALUES ('alice', 0, 100, 'collaboration', 4, 'Helpful.',
                      '["m1"]', 'test-model', 'hash', 0)
            """
        )
        connection.commit()

    detail = service.member("alice", 7)
    assert detail is not None
    assert detail.name == "Alice"
    assert detail.total_messages == 1
    assert detail.scores[0].variable == "collaboration"
    assert detail.scores[0].score == 4
    assert detail.scores[0].evidence[0].message_id == "m1"
    assert detail.scores[0].evidence[0].snippet == "I can help with that."


def test_network_links_replies_and_mentions(store, service, make_message, ms_ago):
    store.add(
        make_message(message_id="m1", author_id="alice", author_name="Alice", created_at=ms_ago(1))
    )
    store.add(
        make_message(
            message_id="m2",
            author_id="bob",
            author_name="Bob",
            created_at=ms_ago(1),
            reply_to_message_id="m1",
            mentions=("carol",),
        )
    )
    network = service.network(7)
    node_ids = {node.id for node in network.nodes}
    assert {"alice", "bob", "carol"} <= node_ids
    edges = {(edge.source, edge.target): edge for edge in network.edges}
    assert ("bob", "alice") in edges
    assert ("bob", "carol") in edges
    assert edges[("bob", "alice")].replies == 1
    assert edges[("bob", "carol")].mentions == 1


def test_eval_health_is_empty_before_first_run(service):
    health = service.eval_health()
    assert health.model is None
    assert health.scores == 0
