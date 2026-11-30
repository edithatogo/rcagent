export { parseDiagram, LIMITS } from './parser.js';
export { externalDiagram, registerDiagrams } from './integration.js';
export type { DiagramKind, DiagramModel, DiagramNode, DiagramEdge, DiagramAnalysis } from './model.js';
export { bowtie, parseBowtie, validateBowtie } from './bowtie.js';
export { faulttree, validateFaulttree } from './faulttree.js';

export { eventtree, validateEventtree } from './eventtree.js';

export { causalloop, validateCausalloop } from './causalloop.js';

export { xmrchart, validateXmrchart } from './xmrchart.js';

import type { Mermaid } from 'mermaid';
import { bowtie } from './bowtie.js';
import { faulttree } from './faulttree.js';

import { eventtree } from './eventtree.js';

import { causalloop } from './causalloop.js';

import { xmrchart } from './xmrchart.js';

export const investigationDiagrams = [bowtie, faulttree, eventtree, causalloop, xmrchart];
export async function registerInvestigationDiagrams(mermaid: Mermaid): Promise<void> {
  await mermaid.registerExternalDiagrams(investigationDiagrams);
}
