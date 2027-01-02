// Receiving-integrator fragment: append to the existing public index.d.ts.
// Uses its established PedigreeDocument, PedigreeDiagnostic, parentage and host types.
export type PedigreeConformanceProfile = 'source-preserving-canonical-v1' | 'nsgc-2025corr-assertions-v1';
export type PedigreeConformanceState = 'conformant' | 'partial' | 'unsupported' | 'ambiguous' | 'inapplicable' | 'violation' | 'not-assessed';
export interface PedigreeConformanceOptions extends PedigreeHostOptions {
  profile?: PedigreeConformanceProfile;
  probandConditionId?: string;
}
export interface PedigreeConformanceFinding {
  profileId: PedigreeConformanceProfile;
  profileVersion: '1.0.0';
  requirementId: string;
  source: { url: string; edition: string; authority: string; doi?: string; locator: string };
  path: string;
  expected: string;
  observed: unknown;
  state: PedigreeConformanceState;
  severity: 'error' | 'warning' | 'information';
  reason: string;
  lossAction: 'preserve-source-and-report' | 'preserve-source';
}
export interface PedigreeConformanceResult {
  profileId: PedigreeConformanceProfile;
  profileVersion: '1.0.0';
  structuralValid: boolean;
  status: 'conformant' | 'partial' | 'violation';
  results: PedigreeConformanceFinding[];
  counts: Record<PedigreeConformanceState, number>;
  validationDiagnostics: PedigreeDiagnostic[];
  notAssessed: string[];
}
export function assessPedigreeConformance(document: unknown, options?: PedigreeConformanceOptions): PedigreeConformanceResult;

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
export function projectPedigreeAnalysis(document: PedigreeDocument, options: PedigreeAnalysisOptions): PedigreeAnalysisResult;
