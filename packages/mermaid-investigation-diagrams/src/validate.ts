import { LIMITS, isXmlText } from './parser.js';
import type { Attributes, DiagramModel } from './model.js';

export const META_ATTRIBUTES = ['status', 'evidence', 'counterevidence', 'uncertainty', 'source',
  'recordedAt', 'availableAt', 'canonicalId', 'review'] as const;

export function requireCondition(condition: unknown, message: string): asserts condition {
  if (!condition) throw new Error(message);
}

export function allowedAttributes(attributes: Attributes, allowed: readonly string[], context: string): void {
  for (const [key, value] of Object.entries(attributes)) {
    requireCondition(allowed.includes(key), `${context}: unsupported attribute ${key}`);
    const values = Array.isArray(value) ? value : [value];
    requireCondition(values.length <= LIMITS.points, `${context}: too many attribute values`);
    for (const entry of values) {
      requireCondition(entry === null || typeof entry === 'boolean' ||
        (typeof entry === 'number' && Number.isFinite(entry)) ||
        (typeof entry === 'string' && entry.length <= LIMITS.label && isXmlText(entry)), `${context}: invalid attribute value`);
    }
    if ((META_ATTRIBUTES as readonly string[]).includes(key)) {
      requireCondition(typeof value === 'string' ||
        (['evidence', 'counterevidence'].includes(key) && Array.isArray(value) &&
          value.every(item => typeof item === 'string')), `${context}: invalid metadata ${key}`);
    }
  }
}

export function validateStructure(model: DiagramModel, types: readonly string[], nodeAttributes: readonly string[],
  edgeAttributes: readonly string[], optionAttributes: readonly string[] = []): void {
  for (const [field, value] of Object.entries({ title: model.title, description: model.description, accessibilityTitle: model.accessibilityTitle ?? '' })) {
    requireCondition(typeof value === 'string' && value.length <= LIMITS.label && isXmlText(value),
      `invalid or oversized diagram ${field}`);
  }
  requireCondition(model.loops.length <= LIMITS.edges && model.loops.every(loop => Array.isArray(loop.edges) && loop.edges.length <= LIMITS.edges), 'diagram loop limit exceeded');
  if (model.series !== null) {
    requireCondition(Array.isArray(model.series.values) && model.series.values.length <= LIMITS.points, 'diagram series limit exceeded');
    requireCondition(typeof model.series.name === 'string' && model.series.name.trim() && model.series.name.length <= LIMITS.label && isXmlText(model.series.name), 'invalid series name');
  }
  requireCondition(model.nodes.length <= LIMITS.nodes && model.edges.length <= LIMITS.edges, 'diagram element limit exceeded');
  requireCondition(model.kind === 'xmrchart' || model.nodes.length > 0, 'diagram requires nodes');
  const all = [...model.nodes, ...model.edges, ...model.loops];
  const identifiers = new Set<string>();
  for (const item of all) {
    requireCondition(/^[A-Za-z][A-Za-z0-9_-]{0,63}$/.test(item.id) &&
      !identifiers.has(item.id), `duplicate or invalid id ${item.id}`);
    identifiers.add(item.id);
  }
  for (const node of model.nodes) {
    requireCondition(types.includes(node.type), `unsupported ${model.kind} node type ${node.type}`);
    requireCondition(node.label.trim() && node.label.length <= LIMITS.label && isXmlText(node.label), `invalid label for ${node.id}`);
    allowedAttributes(node.attributes, [...META_ATTRIBUTES, ...nodeAttributes], node.id);
  }
  const nodeIds = new Set(model.nodes.map(node => node.id));
  for (const edge of model.edges) {
    requireCondition(nodeIds.has(edge.from) && nodeIds.has(edge.to), `edge ${edge.id}: unknown endpoint`);
    requireCondition(edge.label.trim() && edge.label.length <= LIMITS.label && isXmlText(edge.label), `invalid label for ${edge.id}`);
    allowedAttributes(edge.attributes, [...META_ATTRIBUTES, ...edgeAttributes], edge.id);
  }
  allowedAttributes(model.options, optionAttributes, 'options');
  requireCondition(model.kind === 'causalloop' || model.loops.length === 0, 'loops are only supported by causalloop');
  requireCondition(model.kind === 'xmrchart' || (model.series === null && model.baseline === null), 'series and baseline are only supported by xmrchart');
}

/** Iterative graph walk: bounded and safe even for malformed cyclic input. */
export function reachable(model: DiagramModel, origin: string, reverse = false): Set<string> {
  const found = new Set<string>();
  const pending = [origin];
  while (pending.length) {
    const current = pending.pop();
    if (current === undefined || found.has(current)) continue;
    found.add(current);
    for (const edge of model.edges) {
      if ((reverse ? edge.to : edge.from) === current) pending.push(reverse ? edge.from : edge.to);
    }
  }
  return found;
}

export function requireAcyclic(model: DiagramModel): void {
  const remaining = new Map(model.nodes.map(node => [node.id, 0]));
  for (const edge of model.edges) remaining.set(edge.to, (remaining.get(edge.to) ?? 0) + 1);
  const queue = [...remaining].filter(([, count]) => count === 0).map(([id]) => id);
  let count = 0;
  while (queue.length) {
    const current = queue.pop(); count++;
    for (const edge of model.edges) {
      if (edge.from !== current) continue;
      const next = (remaining.get(edge.to) ?? 0) - 1;
      remaining.set(edge.to, next);
      if (next === 0) queue.push(edge.to);
    }
  }
  requireCondition(count === model.nodes.length, 'diagram contains a cycle');
}
