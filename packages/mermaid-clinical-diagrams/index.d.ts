import type { DiagramPlugin, Mermaid, Warning } from 'mermaid';

export interface PedigreeDiagnostic { code: string; path: string; message: string }
export interface PedigreeValidation { valid: boolean; diagnostics: PedigreeDiagnostic[] }
export interface PedigreeSource { id: string; label: string; kind: 'synthetic-fixture' }
export interface PedigreeObservation {
  status: 'reported' | 'unknown' | 'not-recorded'; value?: string; sourceRefs: string[];
}
export interface PedigreeFinding {
  id: string; label: string; status: 'present' | 'absent' | 'uncertain' | 'unknown'; sourceRefs: string[];
}
export interface PedigreePerson {
  id: string; label: string; displaySymbol: 'square' | 'circle' | 'diamond'; sourceRefs: string[];
  lifeStatus?: 'alive' | 'deceased' | 'unknown' | 'not-recorded';
  gender?: PedigreeObservation; sexAssignedAtBirth?: PedigreeObservation;
  findings?: PedigreeFinding[]; birthOrder?: number;
}
export interface PedigreeUnion {
  id: string; memberIds: [string, string]; certainty: 'reported' | 'uncertain' | 'unknown'; sourceRefs: string[];
  consanguinity?: { status: 'present' | 'absent' | 'unknown'; sourceRefs: string[] };
}
export interface PedigreeParentage {
  id: string; kind: 'genetic'; parentId: string | null; childId: string;
  certainty: 'reported' | 'uncertain' | 'unknown'; unionId?: string; sourceRefs: string[];
}
export interface PedigreeDocument {
  schemaVersion: '0.1.0' | '0.2.0'; kind: 'pedigree';
  notationProfile: 'nsgc-pedigree-2008-2022-2025corr'; dataClassification: 'synthetic';
  id: string; title: string; sources: PedigreeSource[]; persons: PedigreePerson[];
  unions: PedigreeUnion[]; parentages: PedigreeParentage[]; probandId?: string;
  consultandId?: string; accessibilityTitle?: string; description?: string; shadingFinding?: string;
}
/** Geometry is plain serialisable data; its documented width/height bound the complete SVG. */
export interface PedigreeLayout { width: number; height: number; [key: string]: unknown }
export class PedigreeSyntaxError extends Error {
  readonly line: number; readonly column: number; readonly code: string; readonly diagnostics: PedigreeDiagnostic[];
}
export function validatePedigree(document: unknown): PedigreeValidation;
export function parsePedigree(source: string): PedigreeDocument;
export function layoutPedigree(document: PedigreeDocument): PedigreeLayout;
export function renderPedigree(document: PedigreeDocument, options?: { theme?: 'default' | 'dark'; id?: string }): string;
export const pedigreeDiagram: DiagramPlugin<PedigreeDocument | null, PedigreeLayout>;
export function registerClinicalDiagrams(mermaid: Mermaid): Promise<void>;
export function assertStandalonePedigreeSource(source: string): PedigreeDocument;
export function assertStandaloneSvg(svg: string): void;
export function renderStandalonePedigree(mermaid: Mermaid, id: string, source: string, theme?: 'default' | 'dark'): Promise<{
  svg: string; diagramType: string; document: PedigreeDocument; warnings: Warning[];
}>;
