import { externalDiagram } from './integration.js';
import type { DiagramAnalysis, DiagramModel } from './model.js';
import { renderSwisscheese } from './renderers/swisscheese.js';
import { requireCondition, validateStructure } from './validate.js';

const UNCERTAIN_TRAJECTORY = ['hypothesis', 'unknown', 'unassessed', 'contested'];

/** Validate layer declarations without treating layout or holes as failure evidence. */
export function analyseSwisscheese(model: DiagramModel): DiagramAnalysis {
  requireCondition(model.kind === 'swisscheese', 'analyseSwisscheese requires a swisscheese model');
  validateStructure(model, ['layer'], ['order', 'gap'], ['kind']);
  const layers = new Map<string, { order: number; status: string }>();
  const orders = new Set<number>();
  for (const node of model.nodes) {
    const order = node.attributes.order;
    const gap = node.attributes.gap;
    const status = node.attributes.status;
    requireCondition(typeof order === 'number' && Number.isSafeInteger(order) && order > 0,
      `Swiss Cheese layer ${node.id} requires a positive safe-integer order`);
    requireCondition(!orders.has(order), `Swiss Cheese layer ${node.id} requires a unique order`);
    orders.add(order);
    requireCondition(status === 'unknown' || status === 'failed' || status === 'effective' || status === 'unassessed',
      `Swiss Cheese layer ${node.id} requires explicit status=unknown, failed, effective or unassessed`);
    requireCondition(gap === undefined || gap === null || (typeof gap === 'number' && Number.isFinite(gap) && gap >= 0 && gap <= 1),
      `Swiss Cheese layer ${node.id}: gap must be a position from 0 to 1, null or omitted`);
    layers.set(node.id, { order, status });
  }
  const positions = new Map([...layers].sort(([, left], [, right]) => left.order - right.order).map(([id], index) => [id, index]));
  for (const edge of model.edges) {
    const from = layers.get(edge.from); const to = layers.get(edge.to);
    requireCondition(from && to, `Swiss Cheese edge ${edge.id}: unknown endpoint`);
    const kind = edge.attributes.kind;
    requireCondition(kind === 'sequence' || kind === 'trajectory',
      `Swiss Cheese edge ${edge.id} requires explicit kind=sequence or trajectory`);
    requireCondition(from.order < to.order, `Swiss Cheese edge ${edge.id} must advance in declared layer order`);
    if (kind === 'sequence') continue;
    const fromPosition = positions.get(edge.from); const toPosition = positions.get(edge.to);
    requireCondition(fromPosition !== undefined && toPosition === fromPosition + 1,
      `Swiss Cheese trajectory ${edge.id} must connect adjacent declared layers; do not skip a defence`);
    requireCondition(from.status !== 'effective' && to.status !== 'effective',
      `Swiss Cheese trajectory ${edge.id} cannot assert passage through an effective layer`);
    if (from.status !== 'failed' || to.status !== 'failed') {
      const status = edge.attributes.status;
      requireCondition(typeof status === 'string' && UNCERTAIN_TRAJECTORY.includes(status),
        `Swiss Cheese trajectory ${edge.id} needs an explicit uncertain status for unknown or unassessed layers`);
    }
  }
  return {};
}

export const swisscheese = externalDiagram('swisscheese', analyseSwisscheese, renderSwisscheese);
