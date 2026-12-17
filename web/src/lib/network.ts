import type { NetworkEdge, NetworkNode } from './types'

/** An undirected tie between two members. Both directions are summed. */
export interface Tie {
  id: string
  a: string
  b: string
  weight: number
  replies: number
  mentions: number
}

/** Merge A→B and B→A into one tie. Drop self-loops. */
export function mergeEdges(edges: NetworkEdge[]): Tie[] {
  const ties = new Map<string, Tie>()
  for (const edge of edges) {
    if (edge.source === edge.target) {
      continue
    }
    const [a, b] = edge.source < edge.target ? [edge.source, edge.target] : [edge.target, edge.source]
    const id = `${a}|${b}`
    const tie = ties.get(id) ?? { id, a, b, weight: 0, replies: 0, mentions: 0 }
    tie.weight += edge.weight
    tie.replies += edge.replies
    tie.mentions += edge.mentions
    ties.set(id, tie)
  }
  return [...ties.values()]
}

/**
 * Pick the lowest weight threshold that leaves at most `limit` ties,
 * so a dense graph opens readable. The user can lower it with the slider.
 */
export function defaultMinWeight(ties: Tie[], nodeCount: number): number {
  const limit = Math.max(nodeCount * 2, 20)
  const weights = ties.map((t) => t.weight).sort((x, y) => y - x)
  if (weights.length <= limit) {
    return 1
  }
  return Math.min(weights[limit - 1] + 1, weights[0])
}

export function neighborCount(nodeId: string, ties: Tie[], minWeight: number): number {
  return ties.filter((t) => t.weight >= minWeight && (t.a === nodeId || t.b === nodeId)).length
}

/** Replies and mentions each member sent, from the directed edges. */
export function sentTotals(nodes: NetworkNode[], edges: NetworkEdge[]) {
  const totals = new Map(nodes.map((n) => [n.id, { replies: 0, mentions: 0 }]))
  for (const edge of edges) {
    const entry = totals.get(edge.source)
    if (entry && edge.source !== edge.target) {
      entry.replies += edge.replies
      entry.mentions += edge.mentions
    }
  }
  return totals
}
