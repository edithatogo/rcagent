import type { DiagramAnalysis, DiagramModel } from '../model.js';
import { graphIndex, requireReachable, topologicalOrder } from './common.js';

const EVENTS = new Set(['top', 'intermediate', 'basic', 'undeveloped']);
const GATES = new Set(['and', 'or']);

/** Validate a structural AND/OR fault tree, with shared event identities. */
export function validateFaulttree(model: DiagramModel): DiagramAnalysis {
  const index = graphIndex(model);
  for (const item of [...model.nodes, ...model.edges]) {
    if (item.attributes.probability !== undefined && item.attributes.probability !== null) {
      throw new Error('faulttree probability quantification is not supported');
    }
  }
  for (const node of model.nodes) {
    if (!EVENTS.has(node.type) && !GATES.has(node.type)) {
      throw new Error(`faulttree unsupported node type ${node.type}`);
    }
  }
  const roots = model.nodes.filter(node => node.type === 'top');
  const root = roots[0];
  if (roots.length !== 1 || !root) throw new Error('faulttree requires exactly one top event');
  if ((index.incoming.get(root.id) ?? []).length) {
    throw new Error('faulttree top event cannot have an incoming edge');
  }
  for (const node of model.nodes) {
    const outgoing = index.outgoing.get(node.id) ?? [];
    if (node.type === 'basic' || node.type === 'undeveloped') {
      if (outgoing.length) throw new Error(`faulttree leaf ${node.id} cannot have children`);
    } else if (EVENTS.has(node.type)) {
      const decomposition = outgoing[0];
      const gate = decomposition && index.nodes.get(decomposition.to);
      if (outgoing.length !== 1 || !gate || !GATES.has(gate.type)) {
        throw new Error(`faulttree event ${node.id} requires exactly one decomposition gate`);
      }
    } else {
      const incoming = index.incoming.get(node.id) ?? [];
      const parent = incoming[0] && index.nodes.get(incoming[0].from);
      if (incoming.length !== 1 || !parent || !['top', 'intermediate'].includes(parent.type)) {
        throw new Error(`faulttree gate ${node.id} requires one owning event`);
      }
      if (outgoing.length < 2 || new Set(outgoing.map(edge => edge.to)).size !== outgoing.length) {
        throw new Error(`faulttree gate ${node.id} requires at least two distinct event inputs`);
      }
      for (const edge of outgoing) {
        const child = index.nodes.get(edge.to);
        if (!child || !EVENTS.has(child.type) || child.type === 'top') {
          throw new Error(`faulttree gate ${node.id} must connect to non-top event inputs`);
        }
      }
    }
  }
  requireReachable(index, root.id, 'faulttree');
  topologicalOrder(index, 'faulttree');
  // No probability or cut-set claim is made by this structural renderer.
  return {};
}
