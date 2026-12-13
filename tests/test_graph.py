from hypothesis import given, settings
from hypothesis import strategies as st

from discord_analytics.graph import analyze

USERS = st.sampled_from(["a", "b", "c", "d"])


def test_analyze_counts_interactions():
    report = analyze(
        replies=[("a", "b"), ("a", "b"), ("b", "a")],
        mentions=[("a", "c")],
    )
    alice = report.nodes["a"]
    assert alice.collaborators == 2
    assert alice.replies_sent == 2
    assert alice.replies_received == 1
    assert alice.mentions_sent == 1
    assert alice.mentions_received == 0
    assert alice.reciprocity == 0.5
    assert report.nodes["b"].replies_received == 2
    assert report.nodes["c"].mentions_received == 1
    edges = {(edge.source, edge.target): edge for edge in report.edges}
    assert edges[("a", "b")].replies == 2
    assert edges[("a", "b")].weight == 2
    assert edges[("a", "c")].mentions == 1


def test_self_interactions_are_ignored():
    report = analyze(replies=[("a", "a")], mentions=[("a", "a")])
    assert report.nodes == {}
    assert report.edges == []


@given(
    replies=st.lists(st.tuples(USERS, USERS), max_size=20),
    mentions=st.lists(st.tuples(USERS, USERS), max_size=20),
)
@settings(max_examples=50, deadline=None)
def test_graph_invariants(replies, mentions):
    report = analyze(replies, mentions)
    for node in report.nodes.values():
        assert 0.0 <= node.reciprocity <= 1.0
        assert 0.0 <= node.betweenness <= 1.0
        assert node.collaborators <= len(report.nodes) - 1
        assert node.replies_sent >= 0
        assert node.mentions_sent >= 0
    for edge in report.edges:
        assert edge.source != edge.target
        assert edge.weight == edge.replies + edge.mentions
        assert edge.weight >= 1
