import { externalDiagram } from './integration.js';
import type { DiagramAnalysis, DiagramModel } from './model.js';
import { renderStamp } from './renderers/stamp.js';
import { requireCondition, validateStructure } from './validate.js';

const UCA_CATEGORIES = ['not_provided', 'provided', 'timing_order', 'duration'];

/** Validate a supplied control-structure view, not the completeness of a STAMP analysis. */
export function analyseStamp(model: DiagramModel): DiagramAnalysis {
  requireCondition(model.kind === 'stamp', 'analyseStamp requires a stamp model');
  validateStructure(model, ['controller', 'process', 'constraint', 'unsafe_action'],
    ['UCAcategory', 'context'], ['kind'], ['mode']);
  const mode = model.options.mode;
  requireCondition(mode === 'STAMP' || mode === 'CAST' || mode === 'STPA', 'STAMP requires explicit mode=STAMP, CAST or STPA');
  requireCondition(model.nodes.some(node => node.type === 'controller') && model.nodes.some(node => node.type === 'process'),
    'STAMP requires a controller and a controlled process');
  const nodes = new Map(model.nodes.map(node => [node.id, node]));
  for (const node of model.nodes) {
    const category = node.attributes.UCAcategory;
    const context = node.attributes.context;
    if (node.type !== 'unsafe_action') {
      requireCondition(category === undefined && context === undefined,
        `STAMP node ${node.id}: only unsafe_action nodes support UCAcategory and context`);
      continue;
    }
    if (category !== undefined) requireCondition(typeof category === 'string' && UCA_CATEGORIES.includes(category),
      `STAMP unsafe action ${node.id} has an invalid UCAcategory`);
    if (context !== undefined) requireCondition(typeof context === 'string' && context.trim().length > 0,
      `STAMP unsafe action ${node.id} requires a non-empty context string`);
    if (mode === 'STPA') {
      requireCondition(category !== undefined, `STPA unsafe action ${node.id} requires UCAcategory`);
      requireCondition(context !== undefined, `STPA unsafe action ${node.id} requires an explicit context`);
    }
  }
  for (const edge of model.edges) {
    const kind = edge.attributes.kind;
    const from = nodes.get(edge.from)?.type;
    const to = nodes.get(edge.to)?.type;
    requireCondition(edge.from !== edge.to, `STAMP edge ${edge.id} must connect distinct nodes`);
    requireCondition(kind === 'control' || kind === 'feedback' || kind === 'constraint' || kind === 'unsafe_action',
      `STAMP edge ${edge.id} requires explicit kind=control, feedback, constraint or unsafe_action`);
    if (kind === 'control') requireCondition(from === 'controller' && (to === 'controller' || to === 'process'),
      `STAMP control edge ${edge.id} must run from a controller to a controller or process`);
    if (kind === 'feedback') requireCondition((from === 'process' || from === 'controller') && to === 'controller',
      `STAMP feedback edge ${edge.id} must run from a process or controller to a controller`);
    if (kind === 'constraint') requireCondition(from === 'constraint' && (to === 'controller' || to === 'process' || to === 'unsafe_action'),
      `STAMP constraint edge ${edge.id} must run from a constraint to its controller, process or unsafe action`);
    if (kind === 'unsafe_action') requireCondition(
      (from === 'controller' && to === 'unsafe_action') || (from === 'unsafe_action' && (to === 'process' || to === 'controller')),
      `STAMP unsafe_action edge ${edge.id} must attach a source controller or a controlled target`);
  }
  for (const node of model.nodes) {
    if (node.type === 'constraint') requireCondition(model.edges.some(edge => edge.from === node.id && edge.attributes.kind === 'constraint'),
      `STAMP constraint ${node.id} requires an explicit target`);
    if (node.type !== 'unsafe_action') continue;
    const owners = new Set(model.edges.filter(edge => edge.to === node.id && edge.attributes.kind === 'unsafe_action').map(edge => edge.from));
    requireCondition(owners.size === 1, `STAMP unsafe action ${node.id} requires exactly one source controller`);
    requireCondition(model.edges.some(edge => edge.from === node.id && edge.attributes.kind === 'unsafe_action'),
      `STAMP unsafe action ${node.id} requires at least one controlled target`);
  }
  return {};
}

export const stamp = externalDiagram('stamp', analyseStamp, renderStamp);
