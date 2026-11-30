import { externalDiagram } from './integration.js';
import type { DiagramAnalysis, DiagramModel } from './model.js';
import { renderXmrchart } from './renderers/xmrchart.js';
import { validateXmrchart as analyseSemantics } from './semantics/xmrchart.js';
import { validateStructure } from './validate.js';

export function validateXmrchart(model: DiagramModel): DiagramAnalysis {
  validateStructure(model, [], [], [], ['measure', 'units', 'baselineStable', 'denominator', 'rule']);
  return analyseSemantics(model);
}

export const xmrchart = externalDiagram('xmrchart', validateXmrchart, renderXmrchart);
