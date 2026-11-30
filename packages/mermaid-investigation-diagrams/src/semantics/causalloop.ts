import type { DiagramAnalysis, DiagramModel } from '../model.js';
import { graphIndex, nonemptyText } from './common.js';

/** Calculate the sign of declared hypotheses; this is not causal inference. */
export function validateCausalloop(model: DiagramModel): DiagramAnalysis {
  const index = graphIndex(model, true);
  for (const node of model.nodes) {
    if (node.type !== 'variable') throw new Error('causalloop nodes must be variables');
    if (node.attributes.version !== undefined && !nonemptyText(node.attributes.version)) {
      throw new Error(`causalloop variable ${node.id} version must be non-empty text`);
    }
  }
  for (const edge of model.edges) {
    if (!['+', '-', '?'].some(sign => sign === edge.attributes.sign)) {
      throw new Error(`causalloop edge ${edge.id} sign must be +, - or ?`);
    }
    const delay = edge.attributes.delay;
    if (delay !== undefined && typeof delay !== 'boolean' && !nonemptyText(delay)) {
      throw new Error(`causalloop edge ${edge.id} delay must be a boolean or non-empty description`);
    }
  }
  const loops = new Map<string, 'reinforcing' | 'balancing' | 'unknown'>();
  for (const loop of model.loops) {
    if (loops.has(loop.id)) throw new Error(`causalloop duplicate loop ${loop.id}`);
    if (!loop.edges.length) throw new Error(`causalloop loop ${loop.id} requires a closed path`);
    if (new Set(loop.edges).size !== loop.edges.length) {
      throw new Error(`causalloop loop ${loop.id} repeats an edge`);
    }
    const edges = loop.edges.map(id => {
      const edge = index.edges.get(id);
      if (!edge) throw new Error(`causalloop loop ${loop.id} references unknown edge ${id}`);
      return edge;
    });
    for (let i = 1; i < edges.length; i += 1) {
      if (edges[i - 1]?.to !== edges[i]?.from) {
        throw new Error(`causalloop loop ${loop.id} is not a continuous directed path`);
      }
    }
    if (edges.at(-1)?.to !== edges[0]?.from) {
      throw new Error(`causalloop loop ${loop.id} is not closed`);
    }
    if (new Set(edges.map(edge => edge.from)).size !== edges.length) {
      throw new Error(`causalloop loop ${loop.id} must be a simple cycle without repeated variables`);
    }
    const unknown = edges.some(edge => edge.attributes.sign === '?');
    const negatives = edges.filter(edge => edge.attributes.sign === '-').length;
    loops.set(loop.id, unknown ? 'unknown' : negatives % 2 === 0 ? 'reinforcing' : 'balancing');
  }
  return { loops: Object.fromEntries(loops) };
}
