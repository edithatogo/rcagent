import assert from 'node:assert/strict';
import test from 'node:test';
import { validatePedigree } from '../src/pedigree.mjs';
import { parsePedigree } from '../src/parser.mjs';

const refs = ['S'];
const base = () => ({
  schemaVersion: '0.3.0', kind: 'pedigree', notationProfile: 'nsgc-pedigree-2008-2022-2025corr',
  dataClassification: 'synthetic', id: 'FAMILY', title: '[Synthetic extended family]',
  sources: [{ id: 'S', label: '[Original synthetic record]', kind: 'synthetic-fixture' }],
  persons: ['A', 'B', 'C', 'D', 'E'].map(id => ({ id, label: `[Person ${id}]`, displaySymbol: 'diamond', sourceRefs: [...refs] })),
  unions: [], parentages: [],
});
const edge = (id, parentId, childId, extra = {}) => ({ id, kind: 'genetic', parentId, childId, certainty: parentId === null ? 'unknown' : 'reported', sourceRefs: [...refs], ...extra });
const date = value => ({ status: 'reported', value, sourceRefs: [...refs] });
function accepts(document) {
  const before = JSON.stringify(document);
  assert.deepEqual(validatePedigree(document), { valid: true, diagnostics: [] });
  assert.equal(JSON.stringify(document), before, 'Validation must preserve every supplied record.');
}
function rejects(document, code, path) {
  const result = validatePedigree(document);
  assert.equal(result.valid, false);
  assert.ok(result.diagnostics.some(diagnostic => diagnostic.code === code && diagnostic.path === path), JSON.stringify(result.diagnostics));
}

test('0.3 keeps genetic, donor, gestational and social roles distinct without a two-edge total cap', () => {
  const document = base();
  document.parentages = [
    edge('G1', 'A', 'E', { contribution: 'sperm', donor: true, role: 'paternal' }),
    edge('G2', 'B', 'E', { contribution: 'oocyte', donor: false, role: 'maternal' }),
    edge('G3', 'C', 'E', { contribution: 'mitochondrial', donor: true }),
    edge('GC', 'B', 'E', { kind: 'gestational' }),
    edge('AD', 'D', 'E', { kind: 'adoptive' }),
    edge('FO', 'C', 'E', { kind: 'foster' }),
    edge('SO', 'A', 'E', { kind: 'social' }),
  ];
  document.persons[4].adoption = { status: 'adopted-in', sourceRefs: refs };
  document.reproductiveEvents = [{ id: 'ART', label: '[Supplied ART event]', method: 'ivf', childIds: ['E'], parentageIds: ['G1', 'G2', 'G3', 'GC'], sourceRefs: refs }];
  accepts(document);
  assert.equal(document.unions.length, 0);
  assert.equal(Object.hasOwn(document.persons[4], 'gender'), false);
});

test('new fields remain unavailable to legacy documents without changing legacy meanings', () => {
  for (const schemaVersion of ['0.1.0', '0.2.0']) {
    const document = base(); document.schemaVersion = schemaVersion;
    accepts(document);
    document.multipleBirths = [{ id: 'MB', memberIds: ['C', 'D'], zygosity: 'unknown', sourceRefs: refs }];
    rejects(document, 'UNSUPPORTED_IN_VERSION', '/multipleBirths');
    delete document.multipleBirths;
    document.persons[0].evaluated = { status: 'evaluated', sourceRefs: refs };
    rejects(document, 'UNSUPPORTED_IN_VERSION', '/persons/0/evaluated');
    delete document.persons[0].evaluated;
    document.parentages = [edge('AD', 'A', 'C', { kind: 'adoptive' })];
    rejects(document, 'INVALID_CONSTANT', '/parentages/0/kind');
  }
});

test('mixed multiple births retain explicit monozygotic subgroups without equating parentage', () => {
  const document = base();
  document.multipleBirths = [{ id: 'MB', memberIds: ['C', 'D', 'E'], zygosity: 'mixed', monozygoticSubgroups: [['C', 'D']], sourceRefs: refs }];
  document.parentages = [edge('AC', 'A', 'C'), edge('BD', 'B', 'D')];
  accepts(document);
  assert.equal(document.parentages.length, 2);
  const overlap = structuredClone(document);
  overlap.multipleBirths[0].monozygoticSubgroups.push(['D', 'E']);
  rejects(overlap, 'INVALID_MONOZYGOTIC_SUBGROUP', '/multipleBirths/0/monozygoticSubgroups/1');
  const unknown = structuredClone(document);
  unknown.multipleBirths[0].monozygoticSubgroups[0] = ['C', 'A'];
  rejects(unknown, 'INVALID_MONOZYGOTIC_SUBGROUP', '/multipleBirths/0/monozygoticSubgroups/0');
  const duplicate = structuredClone(document);
  duplicate.multipleBirths.push({ id: 'MB2', memberIds: ['A', 'E'], zygosity: 'unknown', sourceRefs: refs });
  rejects(duplicate, 'DUPLICATE_MULTIPLE_BIRTH_MEMBERSHIP', '/multipleBirths/1/memberIds/1');
});

test('mutually exclusive parentage hypotheses are validated separately with their common base', () => {
  const document = base();
  document.parentageHypotheses = [{ id: 'H1', label: '[Scenario one]', sourceRefs: refs }, { id: 'H2', label: '[Scenario two]', sourceRefs: refs }];
  document.parentages = [edge('AB', 'A', 'B', { hypothesisId: 'H1' }), edge('BA', 'B', 'A', { hypothesisId: 'H2' })];
  accepts(document);
  const cyclic = structuredClone(document);
  cyclic.parentages[1].hypothesisId = 'H1';
  rejects(cyclic, 'DIRECTED_PARENTAGE_CYCLE', '/parentageHypotheses/0');
  const baseCycle = structuredClone(document);
  delete baseCycle.parentages[1].hypothesisId;
  rejects(baseCycle, 'DIRECTED_PARENTAGE_CYCLE', '/parentageHypotheses/0');
  const missing = structuredClone(document);
  missing.parentages[0].hypothesisId = 'MISSING';
  rejects(missing, 'UNKNOWN_HYPOTHESIS', '/parentages/0/hypothesisId');
});

test('typed duplicate edges and non-genetic role assertions fail without prohibiting dual roles', () => {
  const document = base();
  document.parentages = [edge('G', 'A', 'C'), edge('GC', 'A', 'C', { kind: 'gestational' })];
  accepts(document);
  document.parentages[1].donor = true;
  rejects(document, 'PARENTAGE_ROLE_MISMATCH', '/parentages/1/donor');
  delete document.parentages[1].donor;
  document.parentages[1].kind = 'genetic';
  rejects(document, 'DUPLICATE_PARENTAGE', '/parentages/1');
  document.parentages = [edge('AD', 'A', 'B', { kind: 'adoptive' }), edge('FO', 'B', 'A', { kind: 'foster' })];
  rejects(document, 'DIRECTED_PARENTAGE_CYCLE', '/parentages');
});

test('gestational carrier and dual-role declarations are explicit and scenario-specific', () => {
  const document = base();
  document.parentages = [edge('GC', 'A', 'C', { kind: 'gestational', gestationalRole: 'carrier' })];
  accepts(document);
  assert.equal(document.parentages.length, 1, 'A carrier declaration must not manufacture a genetic link.');
  document.parentages.push(edge('G', 'A', 'C'));
  rejects(document, 'GESTATIONAL_ROLE_CONFLICT', '/parentages/0/gestationalRole');
  document.parentages[0].gestationalRole = 'genetic-and-gestational';
  accepts(document);
  document.parentages.pop();
  rejects(document, 'REQUIRED_GENETIC_PARENTAGE', '/parentages/0/gestationalRole');
  document.parentages[0].gestationalRole = 'unknown';
  accepts(document);
  document.parentages[0].kind = 'adoptive';
  rejects(document, 'PARENTAGE_ROLE_MISMATCH', '/parentages/0/gestationalRole');

  document.parentageHypotheses = [{ id: 'H1', label: '[Carrier scenario]', sourceRefs: refs }, { id: 'H2', label: '[Dual-role scenario]', sourceRefs: refs }];
  document.parentages = [
    edge('GC1', 'A', 'C', { kind: 'gestational', gestationalRole: 'carrier', hypothesisId: 'H1' }),
    edge('GC2', 'A', 'C', { kind: 'gestational', gestationalRole: 'genetic-and-gestational', hypothesisId: 'H2' }),
    edge('G2', 'A', 'C', { hypothesisId: 'H2' }),
  ];
  accepts(document);
  delete document.parentages[2].hypothesisId;
  rejects(document, 'GESTATIONAL_ROLE_CONFLICT', '/parentages/0/gestationalRole');
  document.parentages = [edge('UNKNOWN', null, 'C', { kind: 'gestational', gestationalRole: 'genetic-and-gestational' })];
  rejects(document, 'REQUIRED_GENETIC_PARENTAGE', '/parentages/0/gestationalRole');
});

test('known independent triplets retain supplied zygosity instead of becoming unknown', () => {
  const document = base();
  document.multipleBirths = [{ id: 'TRIPLETS', memberIds: ['C', 'D', 'E'], zygosity: 'trizygotic', sourceRefs: refs }];
  accepts(document);
  document.multipleBirths[0].memberIds.push('B');
  rejects(document, 'INVALID_MULTIPLE_BIRTH_GROUP', '/multipleBirths/0');
  document.multipleBirths[0].zygosity = 'polyzygotic';
  accepts(document);
  document.multipleBirths[0].memberIds = ['C', 'D'];
  rejects(document, 'INVALID_MULTIPLE_BIRTH_GROUP', '/multipleBirths/0');
  document.multipleBirths[0].memberIds = ['C', 'D', 'E'];
  document.multipleBirths[0].monozygoticSubgroups = [['C', 'D']];
  rejects(document, 'INVALID_MULTIPLE_BIRTH_GROUP', '/multipleBirths/0');
});

test('supplied ranks apply to an explicit adoptive family without implying a genetic sibship', () => {
  const document = base();
  document.persons[2].birthOrder = 1;
  document.persons[3].birthOrder = 1;
  document.parentages = [edge('AC', 'A', 'C', { kind: 'adoptive' }), edge('AD', 'A', 'D', { kind: 'adoptive' })];
  rejects(document, 'DUPLICATE_BIRTH_ORDER', '/persons/3/birthOrder');
  document.parentages[1].parentId = 'B';
  accepts(document);
  document.parentages[1].parentId = 'A';
  document.parentages[1].certainty = 'uncertain';
  accepts(document);
  document.parentages[1].certainty = 'reported';
  document.parentages.push(edge('UNKNOWN', null, 'D', { kind: 'adoptive' }));
  accepts(document);
  document.parentages.pop();
  document.persons[3].birthOrder = 2;
  accepts(document);
  assert.equal(document.parentages.some(relation => relation.kind === 'genetic'), false);
});

test('new gestational and triplet syntax preserves source declarations and legacy boundaries', () => {
  const document = parsePedigree(`pedigree-beta
data synthetic
source S "[Synthetic gestation and triplets]"
person A "[Gestational carrier]" symbol=diamond source=S
person B "[Child one]" symbol=diamond source=S
person C "[Child two]" symbol=diamond source=S
person D "[Child three]" symbol=diamond source=S
parent GC A -> B kind=gestational gestationalRole=carrier certainty=reported source=S
multipleBirth T B,C,D zygosity=trizygotic source=S`);
  assert.equal(document.parentages[0].gestationalRole, 'carrier');
  assert.equal(document.multipleBirths[0].zygosity, 'trizygotic');
  delete document.multipleBirths;
  document.schemaVersion = '0.2.0';
  rejects(document, 'UNSUPPORTED_IN_VERSION', '/parentages/0/gestationalRole');
});

test('condition, carrier, manifestation and molecular observations remain separate source claims', () => {
  const document = base();
  document.conditions = [{ id: 'K1', label: '[Condition one]', sourceRefs: refs }, { id: 'K2', label: '[Condition two]', sourceRefs: refs }];
  document.shadingConditions = ['K2', 'K1'];
  document.persons[0].findings = [
    { id: 'F1', label: '[Reported condition]', conditionId: 'K1', status: 'present', carrierStatus: 'carrier', clinicalStatus: 'symptomatic', sourceRefs: refs },
    { id: 'F2', label: '[Other reported condition]', conditionId: 'K2', status: 'unknown', clinicalStatus: 'presymptomatic', sourceRefs: refs },
  ];
  document.persons[0].molecularResults = [{ id: 'M', label: '[Reported molecular result]', status: 'reported', gene: 'SYNTHETIC1', variant: 'c.1A>G', zygosity: 'heterozygous', interpretation: '[Supplied interpretation only]', conditionId: 'K1', sourceRefs: refs }];
  accepts(document);
  const ambiguous = structuredClone(document);
  ambiguous.persons[0].findings.push({ id: 'F3', label: '[Contrary record]', conditionId: 'K1', status: 'absent', sourceRefs: refs });
  rejects(ambiguous, 'AMBIGUOUS_CONDITION_FINDING', '/persons/0/findings');
  document.shadingFinding = '[Condition one]';
  rejects(document, 'SHADING_SELECTION_CONFLICT', '/shadingConditions');
});

test('pregnancy outcome, adoption, evaluation and aggregate annotation do not manufacture people', () => {
  const document = base();
  document.persons[0].reproductiveOutcome = { status: 'ectopic', gestationalAge: { status: 'reported', value: 8, unit: 'weeks', sourceRefs: refs }, sourceRefs: refs };
  document.persons[1].adoption = { status: 'adopted', sourceRefs: refs };
  document.persons[2].evaluated = { status: 'evaluated', sourceRefs: refs };
  document.persons[3].groupCount = { value: null, sourceRefs: refs };
  document.persons[4].groupCount = { value: 4, sourceRefs: refs };
  accepts(document);
  assert.equal(document.persons.length, 5);
  assert.equal(document.parentages.length, 0);
  assert.equal(Object.hasOwn(document.persons[4], 'findings'), false);
  document.persons[0].lifeStatus = 'alive';
  accepts(document); // Ectopic location does not assert current fetal viability.
  document.persons[0].reproductiveOutcome.status = 'stillbirth';
  rejects(document, 'PREGNANCY_LIFE_STATUS_CONFLICT', '/persons/0/lifeStatus');
  delete document.persons[0].lifeStatus;
  document.probandId = 'D';
  rejects(document, 'AGGREGATE_IDENTITY_ROLE', '/probandId');
});

test('structured supplied dates and ages preserve precision and reject provably impossible order', () => {
  const document = base();
  document.persons[0].birthDate = date('2000-02-29');
  document.persons[0].deathDate = date('2020');
  document.persons[0].age = { status: 'reported', value: 19.5, unit: 'years', qualifier: 'approximate', asOf: date('2019'), sourceRefs: refs };
  document.unions = [{ id: 'U', memberIds: ['A', 'B'], certainty: 'reported', sourceRefs: refs,
    termination: { status: 'separated', date: date('2018'), sourceRefs: refs }, reproductiveStatus: { status: 'infertility', sourceRefs: refs },
    episodes: [{ id: 'EP', label: '[Relationship episode]', start: date('2010'), end: date('2018'), sourceRefs: refs }] }];
  accepts(document);
  const impossibleDay = structuredClone(document);
  impossibleDay.persons[0].birthDate.value = '2001-02-29';
  rejects(impossibleDay, 'INVALID_DATE', '/persons/0/birthDate/value');
  const wrongOrder = structuredClone(document);
  wrongOrder.unions[0].episodes[0].end.value = '2009';
  rejects(wrongOrder, 'DATE_ORDER_CONFLICT', '/unions/0/episodes/0/end');
  const uncertainOrder = structuredClone(wrongOrder);
  uncertainOrder.unions[0].episodes[0].start.qualifier = 'approximate';
  accepts(uncertainOrder);
  const unknownValue = structuredClone(document);
  unknownValue.persons[0].age.status = 'unknown';
  rejects(unknownValue, 'UNEXPECTED_OBSERVATION_VALUE', '/persons/0/age/value');
});

test('ART events reference supplied children and parentage records rather than creating relationships', () => {
  const document = base();
  document.parentages = [edge('P', 'A', 'B')];
  document.reproductiveEvents = [{ id: 'ART', label: '[Synthetic event]', method: 'ivf', childIds: ['C'], parentageIds: ['P'], sourceRefs: refs }];
  rejects(document, 'REPRODUCTIVE_EVENT_CHILD_MISMATCH', '/reproductiveEvents/0/parentageIds/0');
  document.reproductiveEvents[0].parentageIds = ['MISSING'];
  rejects(document, 'UNKNOWN_PARENTAGE', '/reproductiveEvents/0/parentageIds/0');
  document.reproductiveEvents[0].parentageIds = [];
  accepts(document);
});

test('extended text grammar retains interleaved, explicit supplied source records', () => {
  const document = parsePedigree(`pedigree-beta
data synthetic
monozygotic MB C,D
date EP start status=reported value="2000-04" qualifier=approximate source=S
date C ageAsOf status=reported value="2026-12-31" source=S
gestation C status=reported value=8 unit=weeks source=S
finding F C "[Reported condition]" status=present condition=K carrier=carrier clinical=asymptomatic source=S
molecular M C "[Reported test]" status=reported gene="SYNTHETIC1" variant="c.1A>G" zygosity=heterozygous interpretation="[Supplied]" condition=K source=S
condition K "[Condition]" source=S
shadeConditions K
source S "[Original synthetic record]"
person A "[Person A]" symbol=square source=S
person B "[Person B]" symbol=circle source=S
person C "[Pregnancy outcome]" symbol=diamond source=S
person D "[Person D]" symbol=diamond source=S
person E "[Person E]" symbol=diamond source=S
multipleBirth MB C,D,E zygosity=mixed source=S
pregnancy C status=ectopic source=S
adoption D status=adopted-in source=S
evaluated D status=evaluated source=S
age C status=reported value=6.5 unit=years source=S
parent R A -> C kind=genetic contribution=sperm donor=true role=paternal certainty=reported source=S
parent G B -> C kind=gestational certainty=reported source=S
reproduction ART "[Supplied event]" method=ivf children=C parentages=R,G source=S
union U A B certainty=reported source=S
termination U status=separated source=S
reproductiveStatus U status=infertility source=S
episode EP U "[Earlier relationship]" source=S
`);
  assert.equal(document.schemaVersion, '0.3.0');
  assert.deepEqual(document.multipleBirths[0].monozygoticSubgroups, [['C', 'D']]);
  assert.equal(document.persons[2].reproductiveOutcome.status, 'ectopic');
  assert.equal(document.persons[2].reproductiveOutcome.gestationalAge.value, 8);
  assert.equal(document.persons[2].age.value, 6.5);
  assert.equal(document.persons[2].age.asOf.value, '2026-12-31');
  assert.equal(document.persons[2].molecularResults[0].variant, 'c.1A>G');
  assert.equal(document.unions[0].episodes[0].start.value, '2000-04');
  assert.equal(document.parentages[1].kind, 'gestational');
  assert.equal(document.parentages[0].donor, true);
  assert.deepEqual(document.shadingConditions, ['K']);
});

test('declared clinical input requires a separate host decision over the complete model', () => {
  // These deliberately labelled admission fixtures contain no clinical records.
  const source = 'pedigree-beta\nsource S "[Synthetic admission fixture]"\ndata clinical\nperson A "[Person A]" symbol=diamond source=S';
  assert.throws(() => parsePedigree(source), error => error.diagnostics?.some(diagnostic => diagnostic.code === 'CLINICAL_ADMISSION_REQUIRED'));
  const seen = [];
  const document = parsePedigree(source, { operation: 'parse', admission: {
    authority: '[Synthetic host authority]', purpose: '[Synthetic admission check]',
    authorize(snapshot, context) { seen.push([snapshot, context]); return true; },
  } });
  assert.equal(seen.length, 1);
  assert.equal(seen[0][1].operation, 'parse');
  assert.equal(seen[0][0].sources[0].kind, 'supplied-record');
  assert.equal(document.dataClassification, 'clinical');
  assert.equal(document.title, 'Clinical pedigree');
  assert.equal(Object.isFrozen(seen[0][0].persons), true);
  assert.equal(Object.isFrozen(document), false);
  const legacy = structuredClone(document); legacy.schemaVersion = '0.2.0';
  rejects(legacy, 'INVALID_CONSTANT', '/dataClassification');
  const mismatch = base(); mismatch.sources[0].kind = 'supplied-record';
  rejects(mismatch, 'SOURCE_CLASSIFICATION_MISMATCH', '/sources/0/kind');
});

test('invalid structural or referenced data never reaches the host admission decision', () => {
  const document = base(); document.dataClassification = 'clinical';
  document.sources[0].kind = 'supplied-record'; document.parentages = [edge('R', 'UNKNOWN', 'A')];
  let decisions = 0;
  const result = validatePedigree(document, { admission: {
    authority: '[Synthetic authority]', purpose: '[Synthetic test]', authorize() { decisions += 1; return true; },
  } });
  assert.equal(result.valid, false);
  assert.ok(result.diagnostics.some(diagnostic => diagnostic.code === 'UNKNOWN_PERSON'));
  assert.equal(decisions, 0);
});

test('new annotations enforce references, unique identities and the four-condition display bound', () => {
  const document = base();
  document.conditions = Array.from({ length: 5 }, (_, index) => ({ id: `K${index}`, label: `[Condition ${index}]`, sourceRefs: refs }));
  document.shadingConditions = document.conditions.map(condition => condition.id);
  rejects(document, 'ARRAY_SIZE', '/shadingConditions');
  document.shadingConditions = ['MISSING'];
  rejects(document, 'UNKNOWN_CONDITION', '/shadingConditions/0');
  delete document.shadingConditions;
  document.persons[0].findings = [{ id: 'F', label: '[Finding]', status: 'unknown', conditionId: 'MISSING', sourceRefs: refs }];
  rejects(document, 'UNKNOWN_CONDITION', '/persons/0/findings/0/conditionId');
  delete document.persons[0].findings;
  document.persons[0].molecularResults = [{ id: 'K0', label: '[Result]', status: 'unknown', sourceRefs: refs }];
  rejects(document, 'DUPLICATE_ID', '/conditions/0/id');
  delete document.persons[0].molecularResults;
  document.persons[0].birthDate = { status: 'unknown', sourceRefs: ['MISSING'] };
  rejects(document, 'UNKNOWN_SOURCE', '/persons/0/birthDate/sourceRefs/0');
});

test('multiple-birth assertions reject invented identities, invalid grouping and aggregate members', () => {
  const document = base();
  document.multipleBirths = [{ id: 'MB', memberIds: ['A', 'MISSING'], zygosity: 'unknown', sourceRefs: refs }];
  rejects(document, 'UNKNOWN_PERSON', '/multipleBirths/0/memberIds/1');
  document.multipleBirths[0].memberIds = ['A', 'B'];
  document.persons[0].groupCount = { value: 3, sourceRefs: refs };
  rejects(document, 'AGGREGATE_IDENTITY_ROLE', '/multipleBirths/0/memberIds/0');
  delete document.persons[0].groupCount;
  document.multipleBirths[0].zygosity = 'mixed';
  rejects(document, 'INVALID_MULTIPLE_BIRTH_GROUP', '/multipleBirths/0');
  document.multipleBirths[0].zygosity = 'monozygotic';
  document.multipleBirths[0].monozygoticSubgroups = [['A', 'B']];
  rejects(document, 'INVALID_MONOZYGOTIC_SUBGROUP', '/multipleBirths/0/monozygoticSubgroups/0');
});

test('aggregate counts do not acquire an individual parent or partner identity', () => {
  const document = base(); document.persons[0].groupCount = { value: null, sourceRefs: refs };
  document.parentages = [edge('R', 'A', 'B')];
  rejects(document, 'AGGREGATE_IDENTITY_ROLE', '/parentages/0/parentId');
  document.parentages = [];
  document.unions = [{ id: 'U', memberIds: ['A', 'B'], certainty: 'reported', sourceRefs: refs }];
  rejects(document, 'AGGREGATE_IDENTITY_ROLE', '/unions/0/memberIds/0');
  document.unions = [];
  document.persons[0].findings = [{ id: 'F', label: '[Reported condition]', status: 'present', sourceRefs: refs }];
  rejects(document, 'AGGREGATE_FINDING_STATE', '/persons/0/findings');
});

test('multiple-birth generation constraints account for interactions between separate groups', () => {
  const document = base();
  document.multipleBirths = [{ id: 'M1', memberIds: ['A', 'B'], zygosity: 'unknown', sourceRefs: refs },
    { id: 'M2', memberIds: ['C', 'D'], zygosity: 'unknown', sourceRefs: refs }];
  document.parentages = [edge('AC', 'A', 'C'), edge('DB', 'D', 'B')];
  rejects(document, 'INCOMPATIBLE_MULTIPLE_BIRTH_GENERATION', '/multipleBirths');
  document.parentageHypotheses = [{ id: 'H', label: '[Candidate relationship]', sourceRefs: refs }];
  document.parentages[1].hypothesisId = 'H';
  rejects(document, 'INCOMPATIBLE_MULTIPLE_BIRTH_GENERATION', '/parentageHypotheses/0');
  document.parentages = [edge('AC', 'A', 'C')];
  accepts(document);
});

test('dates and supplied age missingness reject unsupported assertions without calculating ages', () => {
  for (const value of ['0000', '2023-13', '2023-04-31', '2023-00-01', '2023-02-00', 'twenty']) {
    const document = base(); document.persons[0].birthDate = date(value);
    rejects(document, 'INVALID_DATE', '/persons/0/birthDate/value');
  }
  for (const value of ['2000', '2000-02', '2000-02-29', '1900-02-28']) {
    const document = base(); document.persons[0].birthDate = date(value); accepts(document);
  }
  const document = base();
  document.persons[0].birthDate = { status: 'unknown', qualifier: 'approximate', sourceRefs: refs };
  rejects(document, 'UNEXPECTED_OBSERVATION_VALUE', '/persons/0/birthDate/qualifier');
  document.persons[0].birthDate = date('2005'); document.persons[0].deathDate = date('2004');
  rejects(document, 'DATE_ORDER_CONFLICT', '/persons/0/deathDate');
  delete document.persons[0].deathDate;
  document.persons[0].age = { status: 'reported', value: 2, sourceRefs: refs };
  rejects(document, 'REQUIRED_AGE_UNIT', '/persons/0/age/unit');
  document.persons[0].age = { status: 'unknown', unit: 'years', qualifier: 'exact', sourceRefs: refs };
  rejects(document, 'UNEXPECTED_OBSERVATION_VALUE', '/persons/0/age/unit');
  document.persons[0].age = { status: 'reported', value: Number.NaN, unit: 'years', sourceRefs: refs };
  rejects(document, 'INVALID_TYPE', '/persons/0/age/value');
});

const minimalSource = 'pedigree-beta\ndata synthetic\nsource S "[Synthetic source]"\nperson P "[Person P]" symbol=diamond source=S\n';
for (const [name, declaration, message] of [
  ['duplicate annotation', 'evaluated P status=evaluated source=S\nevaluated P status=unknown source=S', /Duplicate evaluated/],
  ['unknown annotation target', 'adoption Q status=adopted source=S', /undeclared person Q/],
  ['unknown union', 'termination U status=ended source=S', /undeclared union U/],
  ['unknown birth group', 'monozygotic MB P,Q', /undeclared multipleBirth MB/],
  ['unsupported date field', 'date P conception status=unknown source=S', /Unsupported date field/],
  ['unquoted date', 'date P birth status=reported value=2001 source=S', /JSON-quoted text/],
  ['date without episode', 'date E start status=unknown source=S', /explicitly declared matching target/],
  ['gestation without outcome', 'gestation P status=reported value=8 unit=weeks source=S', /explicit pregnancy declaration/],
  ['unidentified gestational target', 'gestation Q status=unknown source=S', /undeclared person Q/],
  ['invalid donor boolean', 'parent R ? -> P donor=maybe certainty=unknown source=S', /true or false/],
  ['invalid age literal', 'age P status=reported value=young unit=years source=S', /finite nonnegative decimal/],
  ['invalid aggregate count', 'aggregate P count=many source=S', /integer or n/],
  ['duplicate condition selection', 'shadeConditions K\nshadeConditions K', /Duplicate shadeConditions/],
]) {
  test(`extended syntax rejects ${name}`, () => assert.throws(() => parsePedigree(minimalSource + declaration), error => error.code === 'PEDIGREE_SYNTAX' && message.test(error.message)));
}

test('new grammar preserves explicit unknowns, literal tests and all sourced date attachment positions', () => {
  const document = parsePedigree(`${minimalSource}
person Q "[Person Q]" symbol=diamond source=S
person R "[Sibling group]" symbol=diamond source=S
union U P Q certainty=reported source=S
aggregate R count=3 source=S
pregnancy P status=ongoing source=S
date P outcome status=reported value="2020-02" source=S
date P birth status=unknown source=S
date P death status=not-recorded source=S
age P status=unknown source=S
reproductiveStatus Q status=no-children source=S
termination U status=ended source=S
date U termination status=reported value="2020" source=S
episode E U "[Earlier episode]" source=S
date E end status=reported value="2020" source=S
molecular M P "[Unknown result]" status=unknown gene="SYNTHETIC1" source=S
hypothesis H "[Scenario]" source=S
parent ALT Q -> P kind=social hypothesis=H certainty=uncertain source=S
`);
  assert.equal(document.persons[2].groupCount.value, 3);
  assert.equal(document.persons[0].reproductiveOutcome.date.value, '2020-02');
  assert.equal(document.persons[0].birthDate.status, 'unknown');
  assert.equal(document.unions[0].termination.date.value, '2020');
  assert.equal(document.unions[0].episodes[0].end.value, '2020');
  assert.equal(document.parentages[0].hypothesisId, 'H');
});
