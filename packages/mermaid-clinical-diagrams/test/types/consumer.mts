import { createMermaid, type DiagramPlugin } from 'mermaid';
import {
  parsePedigree, validatePedigree, layoutPedigree, renderPedigree,
  pedigreeDiagram, createPedigreeDiagram, registerClinicalDiagrams,
  assertStandalonePedigreeSource, assertStandaloneSvg, renderStandalonePedigree,
  serializePedigree, deserializePedigree, importPedigree, exportPedigree,
  assessPedigreeConformance, projectPedigreeAnalysis, projectPedigreeAnalysisDag,
  projectPedigreeForKinship2, createKinship2Request, acceptKinship2Result,
  importProfiledPedigree, exportProfiledPedigree, reconstructPedigreeFromReceipt, pedigreeInverseLimit,
  PedigreeSyntaxError, PedigreeInterchangeError,
  type PedigreeDocument, type PedigreeLayout, type PedigreePerson,
  type PedigreeAgeObservation, type PedigreeDateObservation, type PedigreeParentage,
  type PedigreeMultipleBirth, type PedigreeReproductiveEvent,
  type PedigreeAdmissionPolicy, type PedigreeAdmissionContext, type PedigreeOperation,
  type PedigreeInterchangeMappings, type PedigreeExportResult, type PedigreeImportResult,
  type PhenopacketsPedigree, type PedigreeDiagnostic,
  type PedigreeConformanceResult, type PedigreeConformanceState,
  type PedigreeAnalysisResult, type PedigreeAnalysisAssumptions,
  type PedigreeStrictAnalysisOptions, type PedigreeStrictAnalysisResult,
  type PedigreeKinship2AnalysisOptions, type PedigreeEngineOptions,
} from '@rcagent/mermaid-clinical-diagrams';

const source = 'pedigree-beta\ndata synthetic\nsource S "Fixture"\nperson P "[Patient A]" symbol=diamond source=S';
const document: PedigreeDocument = parsePedigree(source);
const valid: boolean = validatePedigree(document).valid;
// @ts-expect-error Validation returns an immutable diagnostics array.
validatePedigree(document).diagnostics.push({ code: 'invented', path: '', message: 'Type-only negative' });
const layout: PedigreeLayout = layoutPedigree(document);
const width: number = layout.width;
const svg: string = renderPedigree(document, { theme: 'dark' });
const plugin: DiagramPlugin<PedigreeDocument | null, PedigreeLayout> = pedigreeDiagram;
const mermaid = createMermaid();
await registerClinicalDiagrams(mermaid);
await mermaid.registerPlugins([plugin]);
const result = await renderStandalonePedigree(mermaid, 'typed-example', source);
const title: string = result.document.title;
const person: PedigreePerson = { id: 'P', label: '[Patient A]', displaySymbol: 'diamond', sourceRefs: ['S'] };
const conformance: PedigreeConformanceResult = assessPedigreeConformance(document, { profile: 'nsgc-2025corr-source-assertions', revision: 1 });
const state: PedigreeConformanceState | undefined = conformance.diagnostics[0]?.state;
const assumptions: PedigreeAnalysisAssumptions = {
  inheritance: 'diploid-autosomal', founders: 'unrelated-noninbred', missingParents: 'unrelated-unobserved',
};
const analysis: PedigreeAnalysisResult = projectPedigreeAnalysisDag(document, { assumptions, allowLoss: true, hypothesisId: null });
const canonicalSource: PedigreeDocument = analysis.retainedSource;
const mappedParent: string | null | undefined = analysis.rows[0]?.paternalId;
// @ts-expect-error No full-standard or unversioned conformance profile is promised.
assessPedigreeConformance(document, { profile: 4 });
// @ts-expect-error Numerical assumptions must be explicit at the public boundary.
projectPedigreeAnalysisDag(document, { allowLoss: true });
// @ts-expect-error This projection does not admit X-linked inheritance.
projectPedigreeAnalysisDag(document, { assumptions: { ...assumptions, inheritance: 'x-linked' } });
// @ts-expect-error A reduced analytical graph is not a lossless family-history interchange.
const analyticalLossless: true = analysis.lossless;
void [state, canonicalSource, mappedParent, analyticalLossless];

const strictProjectionOptions: PedigreeStrictAnalysisOptions = {
  inheritance: 'diploid-autosomal', founderAssumption: 'unrelated-noninbred',
};
const strictProjection: PedigreeStrictAnalysisResult = projectPedigreeAnalysis(document, strictProjectionOptions);
const strictCanonicalSource: PedigreeDocument = strictProjection.canonicalSource;
const strictProfile: 'explicit-diploid-autosomal-v1' = strictProjection.profile;
const strictRevision: 1 = strictProjection.revision;
const strictParentPolicy: 'abstain' = strictProjection.assumptions.missingParentPolicy;
const strictGenotypeEstimated: false = strictProjection.assumptions.genotypeEstimated;
const strictPersonId: string | undefined = strictProjection.ids[0];
const strictParent: string | null | undefined = strictProjection.edges[0]?.parentId;
const strictHypothesis: string | null = strictProjection.selectedHypothesis;
const strictExclusion: 'unselected-hypothesis' | 'non-genetic-assertion' | 'non-autosomal-contribution' | undefined = strictProjection.excludedAssertions[0]?.reason;
const explicitStrictScenario: PedigreeStrictAnalysisResult = projectPedigreeAnalysis(document, {
  ...strictProjectionOptions, hypothesisId: 'H',
});
// @ts-expect-error Strict projection requires explicit analytical options.
projectPedigreeAnalysis(document);
// @ts-expect-error Strict projection requires the inheritance assumption.
projectPedigreeAnalysis(document, { founderAssumption: 'unrelated-noninbred' });
// @ts-expect-error Strict projection requires the founder assumption.
projectPedigreeAnalysis(document, { inheritance: 'diploid-autosomal' });
// @ts-expect-error Strict projection does not support X-linked inheritance.
projectPedigreeAnalysis(document, { inheritance: 'x-linked', founderAssumption: 'unrelated-noninbred' });
// @ts-expect-error The strict projection does not accept the DAG assumptions envelope.
projectPedigreeAnalysis(document, { assumptions, allowLoss: true });
// @ts-expect-error The strict projection abstains instead of inventing unobserved parents.
projectPedigreeAnalysis(document, { ...strictProjectionOptions, missingParents: 'unrelated-unobserved' });
// @ts-expect-error A supplied strict scenario is a string, not an explicit null.
projectPedigreeAnalysis(document, { ...strictProjectionOptions, hypothesisId: null });
// @ts-expect-error The DAG projection retains its distinct assumptions envelope.
projectPedigreeAnalysisDag(document, strictProjectionOptions);
// @ts-expect-error A strict projection result has selected edges, not DAG rows.
strictProjection.rows;
// @ts-expect-error A DAG result exposes retainedSource, not the strict canonicalSource field.
analysis.canonicalSource;
void [strictCanonicalSource, strictProfile, strictRevision, strictParentPolicy, strictGenotypeEstimated,
  strictPersonId, strictParent, strictHypothesis, strictExclusion, explicitStrictScenario];

const strictAssumptions: PedigreeKinship2AnalysisOptions = { inheritance: 'diploid-autosomal', founderAssumption: 'unrelated-noninbred' };
const strictSource: PedigreeDocument = projectPedigreeForKinship2(document, strictAssumptions).canonicalSource;
const strictMappings: PedigreeEngineOptions = { ...strictAssumptions, sexByPerson: { P: 'male' } };
const engineRequest = createKinship2Request(document, strictMappings);
const engineResult = acceptKinship2Result(document, strictMappings, {
  requestIdentity: engineRequest.requestIdentity, ids: ['P'], kinship: [[0.5]],
  engine: { name: 'kinship2', version: '1.9.6.2', source: '[Synthetic type fixture]' },
});
const numericalValue: number | undefined = engineResult.inbreeding[0];
const namedExport = exportPedigree(document, { profile: 'plink-fam-categorical-v1', allowLoss: true });
const directExport = exportProfiledPedigree(document, { profile: 'phenopackets-v2-pedigree-json-v1', allowLoss: true });
const reconstructed: PedigreeDocument = reconstructPedigreeFromReceipt(namedExport.data, namedExport.receipt);
const directImport = importProfiledPedigree(directExport.data, { profile: 'phenopackets-v2-pedigree-json-v1', dataClassification: 'synthetic' });
// @ts-expect-error The direct profile import also requires explicit classification.
importProfiledPedigree('F A 0 0 0 -9', { profile: 'plink-fam-categorical-v1' });
// @ts-expect-error Strict projection does not support an implicit missing-parent assumption.
projectPedigreeForKinship2(document, { ...strictAssumptions, missingParents: 'unrelated-unobserved' });
// @ts-expect-error Engine sex mappings are explicit categorical values.
createKinship2Request(document, { ...strictAssumptions, sexByPerson: { P: 1 } });
// @ts-expect-error Numerical results must bind to the requested source and scenario.
acceptKinship2Result(document, strictMappings, { ids: ['P'], kinship: [[0.5]], engine: { name: 'kinship2', version: '1.9.6.2', source: '[Synthetic]' } });
// @ts-expect-error A conversion receipt is not a bare source document.
reconstructPedigreeFromReceipt(namedExport.data, document);
// @ts-expect-error Inverse assessment accepts only three declared input classes.
pedigreeInverseLimit('family-tree');
void [strictSource, numericalValue, reconstructed, directImport];

// This file is compiled with strict, noUncheckedIndexedAccess, and
// exactOptionalPropertyTypes. It is an external consumer of the package exports;
// every clinical-looking value below is a synthetic type-qualification fixture.
const recordedDate: PedigreeDateObservation = {
  status: 'reported', value: '2000-04', qualifier: 'approximate', sourceRefs: ['S'],
};
const recordedAge: PedigreeAgeObservation = {
  status: 'reported', value: 8, unit: 'weeks', qualifier: 'exact',
  asOf: recordedDate, sourceRefs: ['S'],
};
const extendedPerson: PedigreePerson = {
  id: 'CHILD', label: '[Synthetic child]', displaySymbol: 'diamond', sourceRefs: ['S'],
  lifeStatus: 'alive', birthOrder: 1, birthDate: recordedDate,
  deathDate: { status: 'not-recorded', sourceRefs: ['S'] }, age: recordedAge,
  gender: { status: 'unknown', sourceRefs: ['S'] },
  sexAssignedAtBirth: { status: 'not-recorded', sourceRefs: ['S'] },
  reproductiveOutcome: {
    status: 'live-birth', gestationalAge: { ...recordedAge, value: 40 },
    date: recordedDate, sourceRefs: ['S'],
  },
  adoption: { status: 'adopted-in', sourceRefs: ['S'] },
  evaluated: { status: 'evaluated', sourceRefs: ['S'] },
  findings: [{
    id: 'F1', label: '[Synthetic condition]', conditionId: 'C1', status: 'present',
    carrierStatus: 'carrier', clinicalStatus: 'asymptomatic', sourceRefs: ['S'],
  }],
  molecularResults: [{
    id: 'M1', label: '[Synthetic molecular result]', status: 'reported',
    gene: 'SYNTHETIC1', variant: 'c.1A>G', zygosity: 'heterozygous',
    interpretation: 'Synthetic observation', conditionId: 'C1', sourceRefs: ['S'],
  }],
};
const gestationalParentage: PedigreeParentage = {
  id: 'G1', parentId: 'GESTATOR', childId: 'CHILD', kind: 'gestational',
  gestationalRole: 'carrier', certainty: 'reported', sourceRefs: ['S'],
};
const geneticParentage: PedigreeParentage = {
  id: 'R1', parentId: 'DONOR', childId: 'CHILD', kind: 'genetic',
  contribution: 'sperm', donor: true, role: 'paternal', certainty: 'reported', sourceRefs: ['S'],
};
const multipleBirth: PedigreeMultipleBirth = {
  id: 'BIRTH', memberIds: ['CHILD', 'TWIN', 'TRIPLET'], zygosity: 'mixed',
  monozygoticSubgroups: [['CHILD', 'TRIPLET']], sourceRefs: ['S'],
};
const reproductiveEvent: PedigreeReproductiveEvent = {
  id: 'ART', label: '[Synthetic IVF event]', method: 'ivf',
  childIds: ['CHILD'], parentageIds: ['R1', 'G1'], sourceRefs: ['S'],
};
const expandedDocument: PedigreeDocument = {
  schemaVersion: '0.3.0', kind: 'pedigree',
  notationProfile: 'nsgc-pedigree-2008-2022-2025corr', dataClassification: 'synthetic',
  id: 'TYPES', title: 'Synthetic type qualification',
  accessibilityTitle: 'Synthetic expanded pedigree', description: 'Invented source records only.',
  sources: [{ id: 'S', label: 'Synthetic fixture', kind: 'synthetic-fixture' }],
  persons: [
    extendedPerson,
    ...['DONOR', 'GESTATOR', 'ADOPTER', 'PARTNER', 'TWIN', 'TRIPLET'].map((id): PedigreePerson => ({
      id, label: `[Synthetic ${id}]`, displaySymbol: 'diamond', sourceRefs: ['S'],
    })),
    {
      id: 'GROUP', label: '[Synthetic aggregate]', displaySymbol: 'diamond', sourceRefs: ['S'],
      groupCount: { value: null, sourceRefs: ['S'] },
    },
  ],
  unions: [{
    id: 'U1', memberIds: ['ADOPTER', 'PARTNER'], certainty: 'reported', sourceRefs: ['S'],
    consanguinity: { status: 'absent', sourceRefs: ['S'] },
    termination: { status: 'separated', date: recordedDate, sourceRefs: ['S'] },
    reproductiveStatus: { status: 'infertility', sourceRefs: ['S'] },
    episodes: [{
      id: 'E1', label: '[Synthetic episode]',
      start: { status: 'reported', value: '1990', sourceRefs: ['S'] },
      end: recordedDate, sourceRefs: ['S'],
    }],
  }],
  parentages: [
    geneticParentage, gestationalParentage,
    {
      id: 'A1', parentId: 'ADOPTER', childId: 'CHILD', kind: 'adoptive',
      certainty: 'reported', sourceRefs: ['S'],
    },
    {
      id: 'H1R', parentId: 'PARTNER', childId: 'TWIN', kind: 'genetic',
      hypothesisId: 'H1', certainty: 'uncertain', sourceRefs: ['S'],
    },
  ],
  conditions: [{ id: 'C1', label: '[Synthetic condition]', sourceRefs: ['S'] }],
  shadingConditions: ['C1'], multipleBirths: [multipleBirth], reproductiveEvents: [reproductiveEvent],
  parentageHypotheses: [{ id: 'H1', label: '[Synthetic candidate]', sourceRefs: ['S'] }],
  probandId: 'CHILD', consultandId: 'ADOPTER',
};

const admission: PedigreeAdmissionPolicy = {
  authority: 'Type qualification fixture host', purpose: 'Synthetic fixture qualification',
  authorize(snapshot, context) {
    const capturedContext: PedigreeAdmissionContext = context;
    const operation: PedigreeOperation = capturedContext.operation;
    const classification: PedigreeDocument['dataClassification'] = snapshot.dataClassification;
    // @ts-expect-error A policy cannot rewrite the source document identity.
    snapshot.id = 'REWRITTEN';
    // @ts-expect-error The operation presented to the policy is readonly.
    context.operation = 'export';
    void operation;
    return classification === 'synthetic';
  },
};
const operations: PedigreeOperation[] = [
  'validate', 'parse', 'layout', 'render', 'serialize', 'deserialize', 'import', 'export',
];
const admittedPlugin: DiagramPlugin<PedigreeDocument | null, PedigreeLayout> = createPedigreeDiagram({ admission });
await registerClinicalDiagrams(mermaid, { admission });
await mermaid.registerPlugins([admittedPlugin]);
const parsedWithPolicy: PedigreeDocument = parsePedigree(source, { admission, operation: 'parse' });
const validationWithPolicy = validatePedigree(expandedDocument, { admission, operation: 'validate' });
const policyDiagnostic: PedigreeDiagnostic | undefined = validationWithPolicy.diagnostics[0];
const admittedLayout: PedigreeLayout = layoutPedigree(expandedDocument, { admission });
const admittedSvg: string = renderPedigree(expandedDocument, { admission, id: 'typed-expanded', theme: 'default' });
const standaloneDocument: PedigreeDocument = assertStandalonePedigreeSource(source, { admission });
assertStandaloneSvg(admittedSvg);
const admittedStandalone = await renderStandalonePedigree(mermaid, 'typed-admitted', source, 'dark', { admission });
const canonical: string = serializePedigree(expandedDocument, { admission });
const decoded: PedigreeDocument = deserializePedigree(canonical, { admission });

const mappings: PedigreeInterchangeMappings = {
  sexByPerson: { DONOR: 'male', GESTATOR: 'female', CHILD: 'unknown', ADOPTER: 'other' },
  parentSlots: { CHILD: { paternal: 'DONOR', maternal: null } },
  externalIds: { CHILD: 'external-child', DONOR: 'external-donor' },
  familyIds: { CHILD: 'family-one', DONOR: 'family-one' },
  conditionId: 'C1',
};
const reduced: PedigreeExportResult = exportPedigree(expandedDocument, {
  format: 'plink-fam', ...mappings, familyId: 'family-one', allowLoss: true, admission,
});
const alwaysReduced: false = reduced.lossless;
const reductionDiagnostic: PedigreeDiagnostic | undefined = reduced.losses[0];
const payload: string | PhenopacketsPedigree = reduced.data;
if (typeof payload !== 'string') {
  const exportedSex: 'MALE' | 'FEMALE' | 'UNKNOWN_SEX' | 'OTHER_SEX' | undefined = payload.persons[0]?.sex;
  void exportedSex;
}
const component: PhenopacketsPedigree = {
  persons: [{
    familyId: 'family-one', individualId: 'person-one', paternalId: '0', maternalId: '0',
    sex: 'UNKNOWN_SEX', affectedStatus: 'MISSING',
  }],
};
const componentExport: PedigreeExportResult = exportPedigree(expandedDocument, {
  format: 'phenopackets-v2', findingLabel: '[Synthetic condition]', allowLoss: true, admission,
});
const imported: PedigreeImportResult = importPedigree(component, {
  format: 'phenopackets-v2', dataClassification: 'synthetic',
  sourceLabel: 'Synthetic component', conditionLabel: '[Synthetic condition]', admission,
});
const importedDocument: PedigreeDocument = imported.document;
const importedSex: 'male' | 'female' | 'unknown' | 'other' | undefined = imported.mappings.sexByPerson?.['P1'];
const importedLossless: false = imported.lossless;
const importedFam: PedigreeImportResult = importPedigree('F P 0 0 0 -9', {
  format: 'plink-fam', dataClassification: 'synthetic', admission,
});
try {
  parsePedigree('pedigree-beta\ninvalid');
  deserializePedigree('{');
} catch (error: unknown) {
  if (error instanceof PedigreeSyntaxError) {
    const location: [number, number, string] = [error.line, error.column, error.code];
    void location;
  } else if (error instanceof PedigreeInterchangeError) {
    const diagnostic: PedigreeDiagnostic | undefined = error.diagnostics[0];
    void diagnostic;
  }
}

// @ts-expect-error Unsupported display symbols must be rejected at authoring time too.
person.displaySymbol = 'triangle';
// @ts-expect-error Only the explicitly supported themes are part of this API.
renderPedigree(document, { theme: 'unrecognised' });
// @ts-expect-error A gestational role must be one of the explicit source roles.
gestationalParentage.gestationalRole = 'surrogate';
// @ts-expect-error Zygosity uses the declared nomenclature, not an ambiguous synonym.
multipleBirth.zygosity = 'identical';
// @ts-expect-error Admission is a host policy, not a source-controlled flag.
createPedigreeDiagram({ admission: true });
// @ts-expect-error An asynchronous decision cannot authorise a synchronous operation.
const asyncAdmission: PedigreeAdmissionPolicy = { authority: 'Fixture', purpose: 'Fixture', authorize: async () => true };
// @ts-expect-error Policies can only be invoked for documented public operations.
validatePedigree(document, { admission, operation: 'diagnose' });
// @ts-expect-error This adapter is for the six-field FAM format, not genotype-bearing PED.
exportPedigree(document, { format: 'plink-ped' });
// @ts-expect-error Explicit external sex mappings do not accept raw numeric encodings.
exportPedigree(document, { format: 'plink-fam', sexByPerson: { P: 1 } });
// @ts-expect-error Parent inference is not a supported interchange option.
exportPedigree(document, { format: 'plink-fam', assumeParentsFromUnion: true });
// @ts-expect-error A lossy export requires a boolean option, not a truthy string.
exportPedigree(document, { format: 'plink-fam', allowLoss: 'yes' });
// @ts-expect-error Imported data must explicitly declare its classification.
importPedigree('F P 0 0 0 -9', { format: 'plink-fam' });
// @ts-expect-error Canonical interchange does not accept unsupported host options.
serializePedigree(document, { inferMissingParents: true });
// @ts-expect-error Exact optional types distinguish omitted policy from explicit undefined.
renderPedigree(document, { admission: undefined });
void [
  valid, width, svg, title, person, operations, parsedWithPolicy, policyDiagnostic,
  admittedLayout, standaloneDocument, admittedStandalone, decoded, alwaysReduced,
  reductionDiagnostic, componentExport, importedDocument, importedSex, importedLossless,
  importedFam, asyncAdmission,
];

// Validation freezes its outer result, diagnostics list and each entry.
const frozenValidationResult = validatePedigree({});
// @ts-expect-error Runtime-frozen result properties cannot be assigned.
frozenValidationResult.valid = true;
// @ts-expect-error Runtime-frozen result properties cannot be replaced.
frozenValidationResult.diagnostics = [];
const frozenDiagnosticEntry = frozenValidationResult.diagnostics[0];
if (frozenDiagnosticEntry) {
  // @ts-expect-error Runtime-frozen diagnostic entries are readonly.
  frozenDiagnosticEntry.message = 'Synthetic declaration probe';
}
