"""Collaboration metrics from replies and mentions."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

import networkx as nx


@dataclass(frozen=True, slots=True)
class EdgeStat:
    """Interaction counts for one ordered member pair."""

    source: str
    target: str
    replies: int
    mentions: int

    @property
    def weight(self) -> int:
        return self.replies + self.mentions


@dataclass(frozen=True, slots=True)
class NodeStat:
    """Collaboration metrics for one member."""

    user_id: str
    collaborators: int
    replies_sent: int
    replies_received: int
    mentions_sent: int
    mentions_received: int
    reciprocity: float
    betweenness: float


@dataclass(frozen=True, slots=True)
class CollaborationReport:
    """Nodes and edges for one time range."""

    nodes: dict[str, NodeStat]
    edges: list[EdgeStat]


def analyze(
    replies: Iterable[tuple[str, str]],
    mentions: Iterable[tuple[str, str]],
) -> CollaborationReport:
    """Build the interaction graph and compute one metric row per member."""
    reply_counts = Counter((source, target) for source, target in replies if source != target)
    mention_counts = Counter((source, target) for source, target in mentions if source != target)
    pairs = sorted(set(reply_counts) | set(mention_counts))

    graph: nx.DiGraph = nx.DiGraph()
    for source, target in pairs:
        graph.add_edge(
            source,
            target,
            replies=reply_counts[(source, target)],
            mentions=mention_counts[(source, target)],
        )

    betweenness = nx.betweenness_centrality(graph, normalized=True)
    nodes = {user_id: _node_stat(graph, user_id, betweenness[user_id]) for user_id in graph.nodes}
    edges = [
        EdgeStat(
            source=source,
            target=target,
            replies=reply_counts[(source, target)],
            mentions=mention_counts[(source, target)],
        )
        for source, target in pairs
    ]
    return CollaborationReport(nodes=nodes, edges=edges)


def _node_stat(graph: nx.DiGraph, user_id: str, betweenness: float) -> NodeStat:
    predecessors = set(graph.predecessors(user_id))
    successors = set(graph.successors(user_id))
    neighbors = predecessors | successors
    mutual = sum(
        1
        for other in neighbors
        if graph.has_edge(user_id, other) and graph.has_edge(other, user_id)
    )
    return NodeStat(
        user_id=user_id,
        collaborators=len(neighbors),
        replies_sent=sum(data["replies"] for _, _, data in graph.out_edges(user_id, data=True)),
        replies_received=sum(data["replies"] for _, _, data in graph.in_edges(user_id, data=True)),
        mentions_sent=sum(data["mentions"] for _, _, data in graph.out_edges(user_id, data=True)),
        mentions_received=sum(
            data["mentions"] for _, _, data in graph.in_edges(user_id, data=True)
        ),
        reciprocity=(mutual / len(neighbors)) if neighbors else 0.0,
        betweenness=float(betweenness),
    )
