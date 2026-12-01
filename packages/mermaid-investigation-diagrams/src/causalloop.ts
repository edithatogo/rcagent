import { externalDiagram } from './integration.js';
import type { DiagramAnalysis, DiagramModel } from './model.js';
import { renderCausalloop } from './renderers/causalloop.js';
import { validateCausalloop as analyseSemantics } from './semantics/causalloop.js';
import { validateStructure } from './validate.js';

export function validateCausalloop(model: DiagramModel): DiagramAnalysis {
  validateStructure(model, ['variable'], ['version'], ['sign', 'delay'], []);
  return analyseSemantics(model);
}

export const causalloop = externalDiagram('causalloop', validateCausalloop, renderCausalloop);
