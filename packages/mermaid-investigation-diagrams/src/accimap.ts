import { externalDiagram } from './integration.js';
import type { DiagramAnalysis, DiagramModel } from './model.js';
import { renderAccimap } from './renderers/accimap.js';
import { requireCondition, validateStructure } from './validate.js';

/** Validate declared placement and relationship types without deriving causal links. */
export function analyseAccimap(model: DiagramModel): DiagramAnalysis {
  requireCondition(model.kind === 'accimap', 'analyseAccimap requires an accimap model');
  validateStructure(model, ['factor', 'event'], ['level'], ['kind'], ['levels']);
  const levels = model.options.levels;
  requireCondition(Array.isArray(levels), 'AcciMap requires an array of explicitly named levels');
  requireCondition(levels.length >= 2 && levels.length <= 12, 'AcciMap requires two to twelve named levels');
  const names = new Set<string>();
  for (const level of levels) {
    requireCondition(typeof level === 'string' && level.trim().length > 0, 'AcciMap level names must be non-empty strings');
    requireCondition(!names.has(level.trim()), 'AcciMap level names must be unique after trimming');
    names.add(level.trim());
  }
  for (const node of model.nodes) {
    const level = node.attributes.level;
    requireCondition(typeof level === 'number' && Number.isInteger(level) && level >= 1 && level <= levels.length,
      `AcciMap node ${node.id} requires an integer level from 1 to ${levels.length}`);
  }
  for (const edge of model.edges) {
    requireCondition(edge.attributes.kind === 'causal' || edge.attributes.kind === 'context' || edge.attributes.kind === 'dependency',
      `AcciMap edge ${edge.id} requires explicit kind=causal, context or dependency`);
    requireCondition(edge.from !== edge.to, `AcciMap edge ${edge.id} must connect distinct nodes`);
  }
  return {};
}

export const accimap = externalDiagram('accimap', analyseAccimap, renderAccimap);
