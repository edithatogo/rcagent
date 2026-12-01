import { externalDiagram } from './integration.js';
import type { DiagramAnalysis, DiagramModel } from './model.js';
import { renderFram } from './renderers/fram.js';
import { validateFram as analyseSemantics } from './semantics/fram.js';
import { validateStructure } from './validate.js';

export function validateFram(model: DiagramModel): DiagramAnalysis {
  validateStructure(model, ['function'], ['input', 'output', 'precondition', 'resource', 'control', 'time', 'role', 'variability'], ['fromAspect', 'toAspect'], []);
  return analyseSemantics(model);
}

export const fram = externalDiagram('fram', validateFram, renderFram);
