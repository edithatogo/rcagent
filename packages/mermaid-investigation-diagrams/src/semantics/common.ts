import type { DiagramEdge, DiagramModel, DiagramNode } from '../model.js';

export interface GraphIndex {
  nodes: Map<string, DiagramNode>;
  edges: Map<string, DiagramEdge>;
  outgoing: Map<string, DiagramEdge[]>;
  incoming: Map<string, DiagramEdge[]>;
}

/** Index only declared identities; never create nodes to repair a reference. */
export function graphIndex(model: DiagramModel, allowLoops = false): GraphIndex {
  if (model.series !== null || model.baseline !== null) {
    throw new Error(`${model.kind} does not accept series or baseline data`);
  }
  if (!allowLoops && model.loops.length) {
    throw new Error(`${model.kind} does not accept loop declarations`);
  }
  if (!model.nodes.length) throw new Error(`${model.kind} requires nodes`);
  const nodes = new Map<string, DiagramNode>();
  const edges = new Map<string, DiagramEdge>();
  const outgoing = new Map<string, DiagramEdge[]>();
  const incoming = new Map<string, DiagramEdge[]>();
  for (const node of model.nodes) {
    if (nodes.has(node.id)) throw new Error(`duplicate node ${node.id}`);
    nodes.set(node.id, node);
    outgoing.set(node.id, []);
    incoming.set(node.id, []);
  }
  for (const edge of model.edges) {
    if (edges.has(edge.id)) throw new Error(`duplicate edge ${edge.id}`);
    const from = outgoing.get(edge.from);
    const to = incoming.get(edge.to);
    if (!from || !to) throw new Error(`unknown endpoint in edge ${edge.id}`);
    edges.set(edge.id, edge);
    from.push(edge);
    to.push(edge);
  }
  return { nodes, edges, outgoing, incoming };
}

export function requireReachable(index: GraphIndex, root: string, kind: string): void {
  const visited = new Set<string>();
  const queue = [root];
  for (let i = 0; i < queue.length; i += 1) {
    const id = queue[i];
    if (id === undefined || visited.has(id)) continue;
    visited.add(id);
    for (const edge of index.outgoing.get(id) ?? []) queue.push(edge.to);
  }
  if (visited.size !== index.nodes.size) {
    throw new Error(`${kind} requires every node reachable from its root`);
  }
}

export function topologicalOrder(index: GraphIndex, kind: string): string[] {
  const remaining = new Map<string, number>();
  const ordered: string[] = [];
  for (const [id, incoming] of index.incoming) {
    remaining.set(id, incoming.length);
    if (!incoming.length) ordered.push(id);
  }
  for (let i = 0; i < ordered.length; i += 1) {
    const id = ordered[i];
    if (id === undefined) continue;
    for (const edge of index.outgoing.get(id) ?? []) {
      const count = (remaining.get(edge.to) ?? 0) - 1;
      remaining.set(edge.to, count);
      if (count === 0) ordered.push(edge.to);
    }
  }
  if (ordered.length !== index.nodes.size) throw new Error(`${kind} contains a cycle`);
  return ordered;
}

export function nonemptyText(value: unknown): value is string {
  return typeof value === 'string' && value.trim().length > 0;
}
