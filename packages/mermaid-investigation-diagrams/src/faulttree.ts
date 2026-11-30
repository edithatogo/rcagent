import { externalDiagram } from './integration.js';
import type { DiagramAnalysis, DiagramModel } from './model.js';
import { renderFaulttree } from './renderers/faulttree.js';
import { validateFaulttree as analyseSemantics } from './semantics/faulttree.js';
import { validateStructure } from './validate.js';

export function validateFaulttree(model: DiagramModel): DiagramAnalysis {
  validateStructure(model, ['top', 'intermediate', 'basic', 'undeveloped', 'and', 'or'], ['probability'], ['probability'], []);
  return analyseSemantics(model);
}

export const faulttree = externalDiagram('faulttree', validateFaulttree, renderFaulttree);
