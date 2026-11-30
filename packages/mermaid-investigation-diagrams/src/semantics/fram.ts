import type { DiagramAnalysis, DiagramModel } from '../model.js';
import { graphIndex, nonemptyText } from './common.js';

const ASPECTS = ['input', 'output', 'precondition', 'resource', 'control', 'time'];
const RECEIVING_ASPECTS = new Set(['I', 'P', 'R', 'C', 'T']);
const ROLES = new Set(['foreground', 'background_source', 'background_sink']);

function unfilled(value: unknown): boolean {
  return value === 'unknown' || value === 'not_applicable';
}

/** Validate named six-aspect functions and Output-to-aspect couplings. */
export function validateFram(model: DiagramModel): DiagramAnalysis {
  const index = graphIndex(model);
  for (const node of model.nodes) {
    if (node.type !== 'function') throw new Error(`fram node ${node.id} must be a function`);
    for (const aspect of ASPECTS) {
      if (!nonemptyText(node.attributes[aspect])) {
        throw new Error(`fram function ${node.id} requires ${aspect} text; use unknown for an unfilled aspect`);
      }
    }
    const variability = node.attributes.variability;
    if (variability !== undefined && !nonemptyText(variability)) {
      throw new Error(`fram function ${node.id} variability must be non-empty text`);
    }
    const role = node.attributes.role === undefined ? 'foreground' : node.attributes.role;
    if (typeof role !== 'string' || !ROLES.has(role)) {
      throw new Error(`fram function ${node.id} has an invalid role`);
    }
    if (role === 'background_source') {
      if (ASPECTS.some(aspect => aspect !== 'output' && !unfilled(node.attributes[aspect])) ||
        (index.incoming.get(node.id) ?? []).length) {
        throw new Error(`fram background_source ${node.id} can define only Output and cannot receive couplings`);
      }
    } else if (role === 'background_sink' &&
      (ASPECTS.some(aspect => aspect !== 'input' && !unfilled(node.attributes[aspect])) ||
        (index.outgoing.get(node.id) ?? []).length ||
        (index.incoming.get(node.id) ?? []).some(edge => edge.attributes.toAspect !== 'I'))) {
      throw new Error(`fram background_sink ${node.id} can define and receive only Input`);
    }
  }
  for (const edge of model.edges) {
    if (edge.attributes.variability !== undefined) {
      throw new Error(`fram coupling ${edge.id} cannot own function variability`);
    }
    if (edge.attributes.fromAspect !== 'O') {
      throw new Error(`fram coupling ${edge.id} must start at an Output aspect`);
    }
    const target = edge.attributes.toAspect;
    if (typeof target !== 'string' || !RECEIVING_ASPECTS.has(target)) {
      throw new Error(`fram coupling ${edge.id} requires receiving aspect I, P, R, C or T`);
    }
  }
  // Functional dependencies may form cycles. They are not causal fault paths.
  return {};
}
