export { parseDiagram, LIMITS } from './parser.js';
export { validateCanonicalView, canonicalSourceKind, validateCanonicalMethodView, renderCanonicalView } from './canonical-view.js';
export type { CanonicalView, CanonicalMethodValidation } from './canonical-view.js';
export { externalDiagram, registerDiagrams } from './integration.js';
export { assertStandaloneDiagramSource, assertStandaloneSvg, renderStandaloneInvestigationDiagram } from './standalone.js';
export type { DiagramKind, DiagramModel, DiagramNode, DiagramEdge, DiagramAnalysis } from './model.js';
export { bowtie, parseBowtie, validateBowtie } from './bowtie.js';
export { faulttree, validateFaulttree } from './faulttree.js';

export { eventtree, validateEventtree } from './eventtree.js';

export { causalloop, validateCausalloop } from './causalloop.js';

export { xmrchart, validateXmrchart } from './xmrchart.js';

export { fram, validateFram } from './fram.js';

export { accimap, analyseAccimap } from './accimap.js';

export { stamp, analyseStamp } from './stamp.js';

export { domainstorytelling, parseDomainstorytelling, validateDomainstorytelling } from './domainstorytelling.js';

export { bpmn, parseBpmn, validateBpmn } from './bpmn/index.js';

export { swisscheese, analyseSwisscheese } from './swisscheese.js';

export { seips, analyseSeips } from './seips.js';

import type { Mermaid } from 'mermaid';
import { bowtie } from './bowtie.js';
import { faulttree } from './faulttree.js';

import { eventtree } from './eventtree.js';

import { causalloop } from './causalloop.js';

import { xmrchart } from './xmrchart.js';

import { fram } from './fram.js';

import { accimap } from './accimap.js';

import { stamp } from './stamp.js';

import { domainstorytelling } from './domainstorytelling.js';

import { bpmn } from './bpmn/index.js';

import { swisscheese } from './swisscheese.js';

import { seips } from './seips.js';

export const investigationDiagrams = [bowtie, faulttree, eventtree, causalloop, xmrchart, fram, accimap, stamp, domainstorytelling, bpmn, swisscheese, seips];
export async function registerInvestigationDiagrams(mermaid: Mermaid): Promise<void> {
  await mermaid.registerExternalDiagrams(investigationDiagrams);
}
