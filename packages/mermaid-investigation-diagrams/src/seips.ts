import { externalDiagram } from './integration.js';
import type { DiagramAnalysis, DiagramModel } from './model.js';
import { renderSeips } from './renderers/seips.js';
import { requireCondition, validateStructure } from './validate.js';

const COMPONENTS = ['person', 'task', 'tool', 'organisation', 'environment'];

/** Keep supplied work-system interactions and alternative descriptions explicit. */
export function analyseSeips(model: DiagramModel): DiagramAnalysis {
  requireCondition(model.kind === 'seips', 'analyseSeips requires a seips model');
  validateStructure(model, [...COMPONENTS, 'process', 'outcome'], ['view'], ['kind', 'view'], ['mode']);
  const mode = model.options.mode;
  requireCondition(mode === 'as_done' || mode === 'as_imagined' || mode === 'comparison',
    'SEIPS requires explicit mode=as_done, as_imagined or comparison');
  const views = new Map<string, string>();
  for (const node of model.nodes) {
    const view = node.attributes.view;
    if (view !== undefined) requireCondition(view === 'as_done' || view === 'as_imagined',
      `SEIPS node ${node.id} requires view=as_done or as_imagined`);
    if (mode === 'comparison') {
      requireCondition(view === 'as_done' || view === 'as_imagined',
        `SEIPS comparison node ${node.id} requires an explicit view`);
      views.set(node.id, view);
    } else {
      requireCondition(view === undefined || view === mode, `SEIPS node ${node.id}: view must match mode=${mode}`);
      views.set(node.id, mode);
    }
  }
  if (mode === 'comparison') requireCondition(new Set(views.values()).size === 2,
    'SEIPS comparison requires nodes from both as_done and as_imagined views');
  const nodes = new Map(model.nodes.map(node => [node.id, node]));
  for (const edge of model.edges) {
    const kind = edge.attributes.kind;
    const view = edge.attributes.view;
    const from = nodes.get(edge.from); const to = nodes.get(edge.to);
    requireCondition(from && to, `SEIPS edge ${edge.id}: unknown endpoint`);
    requireCondition(edge.from !== edge.to, `SEIPS edge ${edge.id} must connect distinct nodes`);
    requireCondition(kind === 'interaction' || kind === 'process' || kind === 'outcome' || kind === 'feedback' || kind === 'comparison',
      `SEIPS edge ${edge.id} requires explicit kind=interaction, process, outcome, feedback or comparison`);
    if (view !== undefined) requireCondition(view === 'as_done' || view === 'as_imagined',
      `SEIPS edge ${edge.id} requires view=as_done or as_imagined`);
    if (kind === 'comparison') {
      requireCondition(mode === 'comparison', `SEIPS comparison edge ${edge.id} requires comparison mode`);
      requireCondition(views.get(from.id) !== views.get(to.id), `SEIPS comparison edge ${edge.id} must connect opposite views`);
      requireCondition(from.type === to.type, `SEIPS comparison edge ${edge.id} must connect the same component type`);
      requireCondition(view === undefined, `SEIPS comparison edge ${edge.id} cannot have a single view`);
      continue;
    }
    requireCondition(views.get(from.id) === views.get(to.id),
      `SEIPS edge ${edge.id} crosses views; declare kind=comparison for a comparison relationship`);
    requireCondition(view === undefined || view === views.get(from.id), `SEIPS edge ${edge.id}: view must match its endpoints' view`);
    if (kind === 'process') requireCondition((COMPONENTS.includes(from.type) || from.type === 'process') && to.type === 'process',
      `SEIPS process edge ${edge.id} must run from a work-system component or process to a process`);
    if (kind === 'outcome') requireCondition((from.type === 'process' || from.type === 'outcome') && to.type === 'outcome',
      `SEIPS outcome edge ${edge.id} must run from a process or outcome to an outcome`);
    if (kind === 'feedback') requireCondition((from.type === 'process' || from.type === 'outcome') && (COMPONENTS.includes(to.type) || to.type === 'process'),
      `SEIPS feedback edge ${edge.id} must run from a process or outcome to a work-system component or process`);
  }
  return {};
}

export const seips = externalDiagram('seips', analyseSeips, renderSeips);
