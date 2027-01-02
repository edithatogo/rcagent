import type { DiagramPlugin, Mermaid, Warning } from 'mermaid';

export interface PedigreeDiagnostic { code: string; path: string; message: string }
export interface PedigreeValidation { readonly valid: boolean; readonly diagnostics: readonly Readonly<PedigreeDiagnostic>[] }
export interface PedigreeSource { id: string; label: string; kind: 'synthetic-fixture' | 'supplied-record' }
export interface PedigreeObservation {
  status: 'reported' | 'unknown' | 'not-recorded'; value?: string; sourceRefs: string[];
}
export interface PedigreeFinding {
  id: string; label: string; status: 'present' | 'absent' | 'uncertain' | 'unknown'; sourceRefs: string[];
  conditionId?: string;
  carrierStatus?: 'carrier' | 'non-carrier' | 'unknown' | 'not-tested';
  clinicalStatus?: 'symptomatic' | 'asymptomatic' | 'presymptomatic' | 'unknown' | 'not-assessed';
}
export interface PedigreeDateObservation {
  status: 'reported' | 'unknown' | 'not-recorded'; value?: string;
  qualifier?: 'exact' | 'approximate' | 'before' | 'after'; sourceRefs: string[];
}
export interface PedigreeAgeObservation {
  status: 'reported' | 'unknown' | 'not-recorded'; value?: number;
  unit?: 'years' | 'months' | 'weeks' | 'days';
  qualifier?: 'exact' | 'approximate' | 'at-least' | 'at-most';
  asOf?: PedigreeDateObservation; sourceRefs: string[];
}
export interface PedigreeReproductiveOutcome {
  status: 'ongoing' | 'live-birth' | 'stillbirth' | 'spontaneous-loss' | 'termination' | 'ectopic' | 'unknown';
  gestationalAge?: PedigreeAgeObservation; date?: PedigreeDateObservation; sourceRefs: string[];
}
export interface PedigreeReproductiveStatus {
  status: 'no-children' | 'infertility' | 'unknown'; sourceRefs: string[];
}
export interface PedigreeMolecularResult {
  id: string; label: string; status: 'reported' | 'unknown' | 'not-recorded';
  gene?: string; variant?: string; zygosity?: string; interpretation?: string;
  conditionId?: string; sourceRefs: string[];
}
export interface PedigreePerson {
  id: string; label: string; displaySymbol: 'square' | 'circle' | 'diamond'; sourceRefs: string[];
  lifeStatus?: 'alive' | 'deceased' | 'unknown' | 'not-recorded';
  gender?: PedigreeObservation; sexAssignedAtBirth?: PedigreeObservation;
  findings?: PedigreeFinding[]; birthOrder?: number;
  birthDate?: PedigreeDateObservation; deathDate?: PedigreeDateObservation; age?: PedigreeAgeObservation;
  reproductiveOutcome?: PedigreeReproductiveOutcome; reproductiveStatus?: PedigreeReproductiveStatus;
  adoption?: { status: 'adopted' | 'adopted-in' | 'adopted-out' | 'unknown'; sourceRefs: string[] };
  evaluated?: { status: 'evaluated' | 'not-evaluated' | 'unknown'; sourceRefs: string[] };
  groupCount?: { value: number | null; sourceRefs: string[] };
  molecularResults?: PedigreeMolecularResult[];
}
export interface PedigreeRelationshipEpisode {
  id: string; label: string; start?: PedigreeDateObservation; end?: PedigreeDateObservation; sourceRefs: string[];
}
export interface PedigreeUnion {
  id: string; memberIds: [string, string]; certainty: 'reported' | 'uncertain' | 'unknown'; sourceRefs: string[];
  consanguinity?: { status: 'present' | 'absent' | 'unknown'; sourceRefs: string[] };
  termination?: { status: 'separated' | 'divorced' | 'ended'; date?: PedigreeDateObservation; sourceRefs: string[] };
  reproductiveStatus?: PedigreeReproductiveStatus; episodes?: PedigreeRelationshipEpisode[];
}
export interface PedigreeParentage {
  id: string; kind: 'genetic' | 'adoptive' | 'foster' | 'social' | 'gestational'; parentId: string | null; childId: string;
  certainty: 'reported' | 'uncertain' | 'unknown'; unionId?: string; sourceRefs: string[];
  contribution?: 'sperm' | 'oocyte' | 'embryo' | 'mitochondrial' | 'unspecified';
  donor?: boolean; role?: 'paternal' | 'maternal' | 'unspecified'; hypothesisId?: string;
  gestationalRole?: 'carrier' | 'genetic-and-gestational' | 'unknown';
}
export interface PedigreeCondition { id: string; label: string; sourceRefs: string[] }
export interface PedigreeMultipleBirth {
  id: string; memberIds: string[]; zygosity: 'monozygotic' | 'dizygotic' | 'trizygotic' | 'polyzygotic' | 'unknown' | 'mixed';
  monozygoticSubgroups?: string[][]; sourceRefs: string[];
}
export interface PedigreeReproductiveEvent {
  id: string; label: string;
  method: 'ivf' | 'icsi' | 'insemination' | 'embryo-transfer' | 'mitochondrial-donation' | 'other' | 'unknown';
  childIds: string[]; parentageIds?: string[]; sourceRefs: string[];
}
export interface PedigreeParentageHypothesis {
  id: string; label: string; sourceRefs: string[];
}
export interface PedigreeDocument {
  schemaVersion: '0.1.0' | '0.2.0' | '0.3.0'; kind: 'pedigree';
  notationProfile: 'nsgc-pedigree-2008-2022-2025corr'; dataClassification: 'synthetic' | 'clinical';
  id: string; title: string; sources: PedigreeSource[]; persons: PedigreePerson[];
  unions: PedigreeUnion[]; parentages: PedigreeParentage[]; probandId?: string;
  consultandId?: string; accessibilityTitle?: string; description?: string; shadingFinding?: string;
  conditions?: PedigreeCondition[]; shadingConditions?: string[]; multipleBirths?: PedigreeMultipleBirth[];
  reproductiveEvents?: PedigreeReproductiveEvent[]; parentageHypotheses?: PedigreeParentageHypothesis[];
}
/** Geometry is plain serialisable data; its documented width/height bound the complete SVG. */
export interface PedigreeLayout { width: number; height: number; [key: string]: unknown }
export class PedigreeSyntaxError extends Error {
  constructor(message: string, line?: number, column?: number, diagnostics?: readonly PedigreeDiagnostic[]);
  readonly line: number; readonly column: number; readonly code: string; readonly diagnostics: readonly PedigreeDiagnostic[];
}
export function validatePedigree(document: unknown, options?: PedigreeInputOptions): PedigreeValidation;
export function parsePedigree(source: string, options?: PedigreeInputOptions): PedigreeDocument;
export function layoutPedigree(document: PedigreeDocument, options?: PedigreeHostOptions): PedigreeLayout;
export function renderPedigree(document: PedigreeDocument, options?: { theme?: 'default' | 'dark'; id?: string; admission?: PedigreeAdmissionPolicy }): string;
export const pedigreeDiagram: DiagramPlugin<PedigreeDocument | null, PedigreeLayout>;
export function createPedigreeDiagram(options?: PedigreeHostOptions): DiagramPlugin<PedigreeDocument | null, PedigreeLayout>;
export function registerClinicalDiagrams(mermaid: Mermaid, options?: PedigreeHostOptions): Promise<void>;
export function assertStandalonePedigreeSource(source: string, options?: PedigreeHostOptions): PedigreeDocument;
export function assertStandaloneSvg(svg: string): void;
export function renderStandalonePedigree(mermaid: Mermaid, id: string, source: string, theme?: 'default' | 'dark', options?: PedigreeHostOptions): Promise<{
  svg: string; diagramType: string; document: PedigreeDocument; warnings: Warning[];
}>;

export type PedigreeOperation = 'validate' | 'parse' | 'layout' | 'render' | 'serialize' | 'deserialize' | 'import' | 'export';
export interface PedigreeAdmissionContext { readonly operation: PedigreeOperation; readonly authority: string; readonly purpose: string }
export interface PedigreeAdmissionPolicy {
  authority: string; purpose: string;
  /** Must return literal true synchronously. Called with a deeply frozen source copy. */
  authorize: (document: Readonly<PedigreeDocument>, context: PedigreeAdmissionContext) => boolean;
}
export interface PedigreeHostOptions { admission?: PedigreeAdmissionPolicy }
export interface PedigreeInputOptions extends PedigreeHostOptions { operation?: PedigreeOperation }
export type PedigreeInterchangeFormat = 'plink-fam' | 'phenopackets-v2';
export interface PedigreeInterchangeMappings {
  sexByPerson?: Record<string, 'male' | 'female' | 'unknown' | 'other'>;
  parentSlots?: Record<string, { paternal?: string | null; maternal?: string | null }>;
  externalIds?: Record<string, string>; familyIds?: Record<string, string>;
  conditionId?: string; findingLabel?: string;
}
export interface PedigreeExportOptions extends PedigreeInterchangeMappings, PedigreeHostOptions {
  format: PedigreeInterchangeFormat; allowLoss?: boolean; familyId?: string;
}
export interface PhenopacketsPedigreePerson {
  familyId: string; individualId: string; paternalId: string; maternalId: string;
  sex: 'MALE' | 'FEMALE' | 'UNKNOWN_SEX' | 'OTHER_SEX';
  affectedStatus: 'AFFECTED' | 'UNAFFECTED' | 'MISSING';
}
export interface PhenopacketsPedigree { persons: PhenopacketsPedigreePerson[] }
export interface PedigreeExportResult {
  format: PedigreeInterchangeFormat; data: string | PhenopacketsPedigree;
  losses: PedigreeDiagnostic[]; lossless: false; mediaType: 'text/plain' | 'application/json';
}
export interface PedigreeImportOptions extends PedigreeHostOptions {
  format: PedigreeInterchangeFormat; dataClassification: 'synthetic' | 'clinical';
  sourceLabel?: string; conditionLabel?: string;
}
export interface PedigreeImportResult {
  format: PedigreeInterchangeFormat; document: PedigreeDocument; mappings: PedigreeInterchangeMappings;
  losses: PedigreeDiagnostic[]; lossless: false;
}
export class PedigreeInterchangeError extends Error {
  constructor(message: string, diagnostics?: readonly PedigreeDiagnostic[]);
  readonly diagnostics: readonly PedigreeDiagnostic[];
}
export function serializePedigree(document: PedigreeDocument, options?: PedigreeHostOptions): string;
export function deserializePedigree(source: string, options?: PedigreeHostOptions): PedigreeDocument;
export function exportPedigree(document: PedigreeDocument, options: import('./src/interchange-profiles.mjs').ProfileOptions): import('./src/interchange-profiles.mjs').ProfiledExportResult;
export function exportPedigree(document: PedigreeDocument, options: PedigreeExportOptions): PedigreeExportResult;
export function importPedigree(input: unknown, options: import('./src/interchange-profiles.mjs').ProfileOptions & Pick<PedigreeImportOptions, 'dataClassification'>): import('./src/interchange-profiles.mjs').ProfiledImportResult;
export function importPedigree(input: unknown, options: PedigreeImportOptions): PedigreeImportResult;

export { assessPedigreeConformance, PEDIGREE_NOTATION_PROFILE, PedigreeConformanceError } from './src/conformance.mjs';
export type { State as PedigreeConformanceState, ProfileDiagnostic as PedigreeProfileDiagnostic, Options as PedigreeConformanceOptions } from './src/conformance.mjs';
export type PedigreeConformanceResult = ReturnType<typeof import('./src/conformance.mjs').assessPedigreeConformance>;

export interface PedigreeAnalysisAssumptions {
  inheritance: 'diploid-autosomal';
  founders: 'unrelated-noninbred';
  missingParents: 'unrelated-unobserved';
}
export interface PedigreeAnalysisOptions extends PedigreeHostOptions, Pick<PedigreeInterchangeMappings, 'parentSlots' | 'sexByPerson'> {
  assumptions: PedigreeAnalysisAssumptions;
  allowLoss?: boolean;
  hypothesisId?: string | null;
}
export interface PedigreeAnalysisRow {
  individualId: string;
  paternalId: string | null;
  maternalId: string | null;
  sex: 'male' | 'female' | 'unknown' | 'other';
  sourceParentageIds: string[];
}
export interface PedigreeAnalysisResult {
  profileId: 'autosomal-dag-v1';
  profileVersion: '1.0.0';
  sourceSchemaVersion: PedigreeDocument['schemaVersion'];
  sourceDocumentId: string;
  scenarioId: string | null;
  assumptions: PedigreeAnalysisAssumptions;
  rows: PedigreeAnalysisRow[];
  monozygoticGroups: { id: string; memberIds: string[]; sourceRefs: string[]; subgroupIndex?: number }[];
  excludedAssertions: { code: 'ASSERTION_NOT_IN_ANALYTICAL_DAG'; path: string; sourceId: string; reason: string }[];
  conditionalAssertions: { code: 'CONDITIONAL_GENETIC_ASSERTION'; path: string; sourceId: string; hypothesisId: string; certainty: PedigreeParentage['certainty'] }[];
  losses: PedigreeDiagnostic[];
  lossless: false;
  retainedSource: PedigreeDocument;
  inverse: string;
}
export function projectPedigreeAnalysisDag(document: PedigreeDocument, options: PedigreeAnalysisOptions): PedigreeAnalysisResult;

export interface PedigreeStrictAnalysisOptions {
  inheritance: 'diploid-autosomal';
  founderAssumption: 'unrelated-noninbred';
  hypothesisId?: string;
  admission?: PedigreeAdmissionPolicy;
}
export interface PedigreeStrictAnalysisResult {
  profile: 'explicit-diploid-autosomal-v1';
  revision: 1;
  sourceDocumentId: string;
  ids: string[];
  edges: PedigreeParentage[];
  founders: string[];
  monozygoticGroups: string[][];
  selectedHypothesis: string | null;
  excludedAssertions: {
    path: string;
    reason: 'unselected-hypothesis' | 'non-genetic-assertion' | 'non-autosomal-contribution';
    assertion: PedigreeParentage;
  }[];
  assumptions: {
    inheritance: 'diploid-autosomal';
    founderAssumption: 'unrelated-noninbred';
    missingParentPolicy: 'abstain';
    genotypeEstimated: false;
  };
  canonicalSource: PedigreeDocument;
  limits: string;
}
export function projectPedigreeAnalysis(document: PedigreeDocument, options: PedigreeStrictAnalysisOptions): PedigreeStrictAnalysisResult;

export { projectPedigreeForKinship2, PEDIGREE_ANALYSIS_PROFILE, PedigreeAnalysisError, createKinship2Request, acceptKinship2Result, pedigreeInverseLimit } from './src/analysis-kinship2.mjs';
export type { AnalysisOptions as PedigreeKinship2AnalysisOptions, EngineOptions as PedigreeEngineOptions, EngineResult as PedigreeEngineResult } from './src/analysis-kinship2.mjs';
export { PEDIGREE_INTERCHANGE_PROFILES, getPedigreeInterchangeProfile, exportProfiledPedigree, importProfiledPedigree, reconstructPedigreeFromReceipt, assessGedcomParentageAssertion } from './src/interchange-profiles.mjs';
export type { ProfileOptions as PedigreeProfileOptions, ConversionReceipt as PedigreeConversionReceipt, ProfiledExportResult as PedigreeProfiledExportResult, ProfiledImportResult as PedigreeProfiledImportResult } from './src/interchange-profiles.mjs';
