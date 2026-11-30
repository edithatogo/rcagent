export { parseDiagram, LIMITS } from './parser.js';
export { externalDiagram, registerDiagrams } from './integration.js';
export type { DiagramKind, DiagramModel, DiagramNode, DiagramEdge, DiagramAnalysis } from './model.js';
export { bowtie, parseBowtie, validateBowtie } from './bowtie.js';
export { faulttree, validateFaulttree } from './faulttree.js';

import type { Mermaid } from 'mermaid';
import { bowtie } from './bowtie.js';
import { faulttree } from './faulttree.js';

export const investigationDiagrams = [bowtie, faulttree];
export async function registerInvestigationDiagrams(mermaid: Mermaid): Promise<void> {
  await mermaid.registerExternalDiagrams(investigationDiagrams);
}
