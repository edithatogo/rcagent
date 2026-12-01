import { externalDiagram } from './integration.js';
import type { DiagramAnalysis, DiagramModel } from './model.js';
import { renderEventtree } from './renderers/eventtree.js';
import { validateEventtree as analyseSemantics } from './semantics/eventtree.js';
import { validateStructure } from './validate.js';

export function validateEventtree(model: DiagramModel): DiagramAnalysis {
  validateStructure(model, ['initiating', 'branch', 'outcome'], ['stage', 'exhaustive'], ['probability', 'skips', 'numerator', 'denominator'], ['stages']);
  return analyseSemantics(model);
}

export const eventtree = externalDiagram('eventtree', validateEventtree, renderEventtree);
