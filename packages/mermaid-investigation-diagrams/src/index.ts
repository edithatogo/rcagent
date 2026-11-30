export { parseDiagram, LIMITS } from './parser.js';
export { externalDiagram, registerDiagrams } from './integration.js';
export type { DiagramKind, DiagramModel, DiagramNode, DiagramEdge, DiagramAnalysis } from './model.js';
export { bowtie, parseBowtie, validateBowtie } from './bowtie.js';

import type { Mermaid } from 'mermaid';
import { bowtie } from './bowtie.js';

export const investigationDiagrams = [bowtie];
export async function registerInvestigationDiagrams(mermaid: Mermaid): Promise<void> {
  await mermaid.registerExternalDiagrams(investigationDiagrams);
}
