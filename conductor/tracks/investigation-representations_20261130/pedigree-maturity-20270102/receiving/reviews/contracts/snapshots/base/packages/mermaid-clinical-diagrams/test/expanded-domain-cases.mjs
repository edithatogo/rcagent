// Original synthetic fixtures. These expected semantics are independent of the
// production parser, layout and renderer; no patient information is used.
export const refs = ['S'];
export const observationDate = (value, qualifier) => ({
  status: 'reported', value, sourceRefs: ['S'], ...(qualifier ? { qualifier } : {}),
});
export const extendedPerson = (id, displaySymbol = 'diamond', extra = {}) => ({
  id, label: '[Person ' + id + ']', displaySymbol, sourceRefs: ['S'], ...extra,
});
export const extendedRelation = (id, parentId, childId, extra = {}) => ({
  id, kind: 'genetic', parentId, childId,
  certainty: parentId === null ? 'unknown' : 'reported', sourceRefs: ['S'], ...extra,
});
export const extendedDocument = (id, persons, extra = {}) => ({
  schemaVersion: '0.3.0', kind: 'pedigree',
  notationProfile: 'nsgc-pedigree-2008-2022-2025corr',
  dataClassification: 'synthetic', id, title: '[Original synthetic family] ' + id,
  sources: [{ id: 'S', label: '[Original synthetic source]', kind: 'synthetic-fixture' }],
  persons, unions: [], parentages: [], ...extra,
});

const children = ['M1', 'M2', 'D1', 'D2', 'U1', 'U2', 'T1', 'T2', 'T3'];
const multipleBirths = extendedDocument('BIRTHS', [
  extendedPerson('A', 'square'), extendedPerson('B', 'circle'),
  ...children.map((id, index) => extendedPerson(id, index % 2 ? 'circle' : 'diamond', { birthOrder: index + 1 })),
], {
  unions: [{ id: 'UNION', memberIds: ['A', 'B'], certainty: 'reported', sourceRefs: ['S'] }],
  parentages: children.flatMap(id => [
    extendedRelation('A_' + id, 'A', id, { unionId: 'UNION' }),
    extendedRelation('B_' + id, 'B', id, { unionId: 'UNION' }),
  ]),
  multipleBirths: [
    { id: 'MONO', memberIds: ['M1', 'M2'], zygosity: 'monozygotic', sourceRefs: ['S'] },
    { id: 'DI', memberIds: ['D1', 'D2'], zygosity: 'dizygotic', sourceRefs: ['S'] },
    { id: 'UNKNOWN', memberIds: ['U1', 'U2'], zygosity: 'unknown', sourceRefs: ['S'] },
    { id: 'MIXED', memberIds: ['T1', 'T2', 'T3'], zygosity: 'mixed', monozygoticSubgroups: [['T1', 'T3']], sourceRefs: ['S'] },
  ],
});

const adoption = extendedDocument('ADOPTION', [
  ...['G1', 'G2', 'A1', 'A2', 'F1', 'S1'].map(id => extendedPerson(id)),
  extendedPerson('CHILD', 'circle', { adoption: { status: 'adopted-in', sourceRefs: ['S'] } }),
  extendedPerson('FOSTERED', 'square'),
], {
  unions: [
    { id: 'GENETIC', memberIds: ['G1', 'G2'], certainty: 'reported', sourceRefs: ['S'] },
    { id: 'ADOPTIVE', memberIds: ['A1', 'A2'], certainty: 'reported', sourceRefs: ['S'] },
  ],
  parentages: [
    extendedRelation('G1C', 'G1', 'CHILD', { unionId: 'GENETIC' }), extendedRelation('G2C', 'G2', 'CHILD', { unionId: 'GENETIC' }),
    extendedRelation('A1C', 'A1', 'CHILD', { kind: 'adoptive', unionId: 'ADOPTIVE' }),
    extendedRelation('A2C', 'A2', 'CHILD', { kind: 'adoptive', unionId: 'ADOPTIVE' }),
    extendedRelation('F1C', 'F1', 'FOSTERED', { kind: 'foster' }),
    extendedRelation('S1C', 'S1', 'FOSTERED', { kind: 'social' }),
  ],
});

const reproduction = extendedDocument('ART', ['SPERM', 'OOCYTE', 'CARRIER', 'INTENDED', 'CHILD'].map(id => extendedPerson(id)), {
  parentages: [
    extendedRelation('SPERM_CHILD', 'SPERM', 'CHILD', { contribution: 'sperm', donor: true, role: 'paternal' }),
    extendedRelation('OOCYTE_CHILD', 'OOCYTE', 'CHILD', { contribution: 'oocyte', donor: false, role: 'maternal' }),
    extendedRelation('GESTATION', 'CARRIER', 'CHILD', { kind: 'gestational', gestationalRole: 'carrier' }),
    extendedRelation('INTENTION', 'INTENDED', 'CHILD', { kind: 'social' }),
  ],
  reproductiveEvents: [
    { id: 'IVF', label: '[Supplied IVF event]', method: 'ivf', childIds: ['CHILD'], parentageIds: ['SPERM_CHILD', 'OOCYTE_CHILD', 'GESTATION'], sourceRefs: ['S'] },
    { id: 'EVENT_ONLY', label: '[Supplied event without parentage assertion]', method: 'unknown', childIds: ['CHILD'], sourceRefs: ['S'] },
  ],
});

const outcomes = ['ongoing', 'live-birth', 'stillbirth', 'spontaneous-loss', 'termination', 'ectopic', 'unknown'];
const pregnancies = extendedDocument('OUTCOMES', outcomes.map((status, index) => extendedPerson('OUTCOME' + index, ['circle', 'square', 'diamond'][index % 3], {
  reproductiveOutcome: { status, gestationalAge: { status: 'reported', value: 8 + index, unit: 'weeks', sourceRefs: ['S'] }, date: observationDate('2000-04', 'approximate'), sourceRefs: ['S'] },
  ...(status === 'ectopic' ? { lifeStatus: 'alive' } : {}),
})), {
  conditions: [{ id: 'K', label: '[Condition K]', sourceRefs: ['S'] }],
  shadingConditions: ['K'],
});
pregnancies.persons[0].findings = [{ id: 'PREGNANCY_FINDING', label: '[Supplied finding]', conditionId: 'K', status: 'present', sourceRefs: ['S'] }];

const conditionIds = ['C1', 'C2', 'C3', 'C4'];
const conditions = extendedDocument('CONDITIONS', [
  extendedPerson('SQUARE', 'square'), extendedPerson('CIRCLE', 'circle'), extendedPerson('DIAMOND'),
  extendedPerson('TRIANGLE', 'diamond', { reproductiveOutcome: { status: 'spontaneous-loss', sourceRefs: ['S'] } }),
], {
  conditions: conditionIds.map(id => ({ id, label: '[Condition ' + id + ']', sourceRefs: ['S'] })),
  shadingConditions: conditionIds,
});
conditions.persons.forEach((person, index) => {
  person.findings = [
    { id: 'F' + index + 'A', label: '[Reported condition one]', conditionId: 'C1', status: 'present', carrierStatus: 'carrier', clinicalStatus: 'symptomatic', sourceRefs: ['S'] },
    { id: 'F' + index + 'B', label: '[Reported condition two]', conditionId: 'C2', status: 'present', carrierStatus: 'non-carrier', clinicalStatus: 'presymptomatic', sourceRefs: ['S'] },
    { id: 'F' + index + 'C', label: '[Reported condition three]', conditionId: 'C3', status: index % 2 ? 'unknown' : 'uncertain', sourceRefs: ['S'] },
  ];
  person.molecularResults = [{ id: 'M' + index, label: '[Reported molecular result]', status: 'reported', gene: 'SYNTHETIC1',
    variant: 'c.1A>G', zygosity: 'heterozygous', interpretation: '[Supplied interpretation]', conditionId: 'C1', sourceRefs: ['S'] }];
});

const history = extendedDocument('HISTORY', [
  extendedPerson('A', 'square', {
    birthDate: observationDate('2000-02-29'), deathDate: { status: 'unknown', sourceRefs: ['S'] },
    age: { status: 'reported', value: 19.5, unit: 'years', qualifier: 'approximate', asOf: observationDate('2019'), sourceRefs: ['S'] },
    evaluated: { status: 'evaluated', sourceRefs: ['S'] },
    reproductiveStatus: { status: 'no-children', sourceRefs: ['S'] },
  }),
  extendedPerson('B', 'circle', { evaluated: { status: 'not-evaluated', sourceRefs: ['S'] } }),
  extendedPerson('C'), extendedPerson('COUNT', 'diamond', { groupCount: { value: 4, sourceRefs: ['S'] } }),
  extendedPerson('UNSPECIFIED', 'diamond', { groupCount: { value: null, sourceRefs: ['S'] } }),
], {
  unions: [{
    id: 'U', memberIds: ['A', 'B'], certainty: 'reported', sourceRefs: ['S'],
    termination: { status: 'divorced', date: observationDate('2018'), sourceRefs: ['S'] },
    reproductiveStatus: { status: 'infertility', sourceRefs: ['S'] },
    episodes: [{ id: 'EP', label: '[Earlier relationship episode]', start: observationDate('2010'), end: observationDate('2018'), sourceRefs: ['S'] }],
  }],
  parentages: [extendedRelation('ADOPTED', 'A', 'C', { kind: 'adoptive' })],
});

const hypotheses = extendedDocument('HYPOTHESES', ['A', 'B', 'C'].map(id => extendedPerson(id)), {
  parentageHypotheses: [
    { id: 'H1', label: '[Alternative one]', sourceRefs: ['S'] },
    { id: 'H2', label: '[Alternative two]', sourceRefs: ['S'] },
  ],
  parentages: [
    extendedRelation('AB', 'A', 'B', { hypothesisId: 'H1', certainty: 'uncertain' }),
    extendedRelation('BA', 'B', 'A', { hypothesisId: 'H2', certainty: 'uncertain' }),
  ],
});

export function freezeFixture(value) {
  if (value !== null && typeof value === 'object') {
    Object.values(value).forEach(freezeFixture);
    Object.freeze(value);
  }
  return value;
}

export const EXPANDED_DOMAIN_CASES = freezeFixture([
  { id: 'multiple-births', document: multipleBirths },
  { id: 'adoption-and-fostering', document: adoption },
  { id: 'assisted-reproduction', document: reproduction },
  { id: 'pregnancy-outcomes', document: pregnancies },
  { id: 'multiple-conditions', document: conditions },
  { id: 'relationship-history', document: history },
  { id: 'alternative-parentage', document: hypotheses },
]);
