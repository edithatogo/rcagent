// Independent, originally authored synthetic examples. Expected relationships
// and roles are stated here, not obtained from the parser, layout or renderer.
const source = { id: 'S1', kind: 'synthetic-fixture', label: '[Synthetic source A]' };
const longPersonId = `P${'L'.repeat(63)}`;
const person = (id, displaySymbol, extra = {}) => ({
  id, label: `[Person ${id}]`, displaySymbol, sourceRefs: ['S1'], ...extra,
});
const union = (id, memberIds, extra = {}) => ({
  id, memberIds, certainty: 'reported', sourceRefs: ['S1'], ...extra,
});
const parent = (id, parentId, childId, unionId, certainty = 'reported') => ({
  id, kind: 'genetic', parentId, childId, certainty, sourceRefs: ['S1'],
  ...(unionId === undefined ? {} : { unionId }),
});
const finding = (id, label, status) => ({ id, label, status, sourceRefs: ['S1'] });
const document = (id, persons, unions, parentages, extra = {}) => ({
  schemaVersion: '0.2.0', kind: 'pedigree',
  notationProfile: 'nsgc-pedigree-2008-2022-2025corr',
  dataClassification: 'synthetic', id, title: `[Case ID] ${id}`,
  sources: [{ ...source }], persons, unions, parentages, ...extra,
});

function freeze(value) {
  if (value !== null && typeof value === 'object') {
    Object.values(value).forEach(freeze);
    Object.freeze(value);
  }
  return value;
}

export const VALID_DOMAIN_CASES = freeze([
  {
    id: 'birth-order-and-distinct-roles',
    document: document('CASE_ORDER', [
      person('A', 'square', {
        lifeStatus: 'deceased',
        gender: { status: 'reported', value: 'man', sourceRefs: ['S1'] },
        sexAssignedAtBirth: { status: 'reported', value: 'female', sourceRefs: ['S1'] },
      }),
      person('B', 'circle'),
      person('YOUNGER', 'diamond', {
        birthOrder: 2, findings: [finding('F1', '[Condition A]', 'present')],
      }),
      person('OLDER', 'circle', {
        birthOrder: 1, findings: [finding('F2', '[Condition A]', 'absent')],
      }),
    ], [union('U1', ['A', 'B'])], [
      parent('R1', 'A', 'YOUNGER', 'U1'), parent('R2', 'B', 'YOUNGER', 'U1'),
      parent('R3', 'A', 'OLDER', 'U1'), parent('R4', 'B', 'OLDER', 'U1'),
    ], {
      probandId: 'YOUNGER', consultandId: 'OLDER', shadingFinding: '[Condition A]',
      accessibilityTitle: '[Synthetic family] — supplied relative birth order',
      description: 'Two explicitly supplied genetic parents and two children.',
    }),
    expected: {
      people: [['A', 'square'], ['B', 'circle'], ['YOUNGER', 'diamond'], ['OLDER', 'circle']],
      unions: [['U1', ['A', 'B']]],
      parentages: [['R1', 'A', 'YOUNGER'], ['R2', 'B', 'YOUNGER'], ['R3', 'A', 'OLDER'], ['R4', 'B', 'OLDER']],
      leftOf: [['OLDER', 'YOUNGER']],
      roles: [['YOUNGER', 'proband'], ['OLDER', 'consultand']],
      deceased: ['A'], shaded: ['YOUNGER'],
      unshaded: ['A', 'B', 'OLDER'],
      assertions: ['Shared descent is justified by both explicit parents.', 'Declaration order must not override supplied birth order.'],
    },
  },
  {
    id: 'coincident-roles-and-independent-display',
    document: document('CASE_ROLES', [person('A', 'square', {
      gender: { status: 'reported', value: 'woman', sourceRefs: ['S1'] },
      sexAssignedAtBirth: { status: 'unknown', sourceRefs: ['S1'] },
      findings: [finding('F1', '[Condition A]', 'absent'), finding('F2', '[Condition B]', 'present')],
    })], [], [], { probandId: 'A', consultandId: 'A', shadingFinding: '[Condition A]' }),
    expected: {
      people: [['A', 'square']], unions: [], parentages: [],
      roles: [['A', 'proband'], ['A', 'consultand']], shaded: [], unshaded: ['A'],
      assertions: ['Roles may coincide.', 'Selected condition controls fill independently of role and other findings.', 'Supplied shape is not overwritten from observation text.'],
    },
  },
  {
    id: 'partial-union-parentage',
    document: document('CASE_PARTIAL', [person('A', 'square'), person('B', 'circle'), person('C', 'diamond')],
      [union('U1', ['A', 'B'])], [parent('R1', 'A', 'C', 'U1')]),
    expected: {
      people: [['A', 'square'], ['B', 'circle'], ['C', 'diamond']],
      unions: [['U1', ['A', 'B']]], parentages: [['R1', 'A', 'C']],
      individualOrigins: [['R1', 'A']],
      forbiddenParentages: [['B', 'C']],
      assertions: ['One supplied parent associated with a union does not declare the other member a genetic parent.'],
    },
  },
  {
    id: 'parents-with-different-union-associations',
    document: document('CASE_SPLIT', [
      person('A', 'square'), person('B', 'circle'), person('C', 'circle'), person('D', 'square'), person('E', 'diamond'),
    ], [union('U1', ['A', 'C']), union('U2', ['B', 'D'])], [
      parent('R1', 'A', 'E', 'U1'), parent('R2', 'B', 'E', 'U2'),
    ]),
    expected: {
      people: [['A', 'square'], ['B', 'circle'], ['C', 'circle'], ['D', 'square'], ['E', 'diamond']],
      unions: [['U1', ['A', 'C']], ['U2', ['B', 'D']]],
      parentages: [['R1', 'A', 'E'], ['R2', 'B', 'E']],
      individualOrigins: [['R1', 'A'], ['R2', 'B']],
      forbiddenParentages: [['C', 'E'], ['D', 'E']],
      forbiddenUnions: [['A', 'B']],
      assertions: ['Two parent records do not manufacture a partnership or ancestry from their separate partners.'],
    },
  },
  {
    id: 'distinct-unidentified-parent-slots',
    document: document('CASE_UNKNOWN', [person('A', 'circle'), person('C', 'diamond'), person('D', 'diamond')], [], [
      parent('R1', 'A', 'C', undefined, 'uncertain'), parent('R2', null, 'C', undefined, 'unknown'),
      parent('R3', 'A', 'D'), parent('R4', null, 'D', undefined, 'unknown'),
    ]),
    expected: {
      people: [['A', 'circle'], ['C', 'diamond'], ['D', 'diamond']], unions: [],
      parentages: [['R1', 'A', 'C'], ['R2', null, 'C'], ['R3', 'A', 'D'], ['R4', null, 'D']],
      unknownSlots: ['R2', 'R4'], uncertainParentages: ['R1'],
      assertions: ['Two unknown slots must not collapse into one invented parent identity.', 'Uncertain genetic parentage is not adoption.'],
    },
  },
  {
    id: 'multiple-unions-and-half-siblings',
    document: document('CASE_HALF', [
      person('A', 'square'), person('B', 'circle'), person('C', 'diamond'),
      person('D', 'square', { birthOrder: 1 }), person('E', 'circle', { birthOrder: 1 }),
    ], [union('U1', ['A', 'B']), union('U2', ['A', 'C'])], [
      parent('R1', 'A', 'D', 'U1'), parent('R2', 'B', 'D', 'U1'),
      parent('R3', 'A', 'E', 'U2'), parent('R4', 'C', 'E', 'U2'),
    ]),
    expected: {
      people: [['A', 'square'], ['B', 'circle'], ['C', 'diamond'], ['D', 'square'], ['E', 'circle']],
      unions: [['U1', ['A', 'B']], ['U2', ['A', 'C']]],
      parentages: [['R1', 'A', 'D'], ['R2', 'B', 'D'], ['R3', 'A', 'E'], ['R4', 'C', 'E']],
      forbiddenParentages: [['C', 'D'], ['B', 'E']],
      assertions: ['A shared parent is represented once.', 'Birth-order ranks in separate complete parent sets need not be globally unique.'],
    },
  },
  {
    id: 'consanguineous-reconnection',
    document: document('CASE_CONSANGUINITY', [
      person('G1', 'square'), person('G2', 'circle'), person('A', 'square'), person('B', 'circle'),
      person('AS', 'circle'), person('BS', 'square'), person('C', 'square'), person('D', 'circle'), person('E', 'diamond'),
    ], [
      union('U1', ['G1', 'G2']), union('U2', ['A', 'AS']), union('U3', ['B', 'BS']),
      union('U4', ['C', 'D'], { consanguinity: { status: 'present', sourceRefs: ['S1'] } }),
    ], [
      parent('R1', 'G1', 'A', 'U1'), parent('R2', 'G2', 'A', 'U1'),
      parent('R3', 'G1', 'B', 'U1'), parent('R4', 'G2', 'B', 'U1'),
      parent('R5', 'A', 'C', 'U2'), parent('R6', 'AS', 'C', 'U2'),
      parent('R7', 'B', 'D', 'U3'), parent('R8', 'BS', 'D', 'U3'),
      parent('R9', 'C', 'E', 'U4'), parent('R10', 'D', 'E', 'U4'),
    ]),
    expected: {
      people: [['G1', 'square'], ['G2', 'circle'], ['A', 'square'], ['B', 'circle'], ['AS', 'circle'], ['BS', 'square'], ['C', 'square'], ['D', 'circle'], ['E', 'diamond']],
      unions: [['U1', ['G1', 'G2']], ['U2', ['A', 'AS']], ['U3', ['B', 'BS']], ['U4', ['C', 'D']]],
      parentages: [['R1', 'G1', 'A'], ['R2', 'G2', 'A'], ['R3', 'G1', 'B'], ['R4', 'G2', 'B'], ['R5', 'A', 'C'], ['R6', 'AS', 'C'], ['R7', 'B', 'D'], ['R8', 'BS', 'D'], ['R9', 'C', 'E'], ['R10', 'D', 'E']],
      consanguineousUnions: ['U4'],
      assertions: ['Reconnecting ancestry is accepted without duplicating people or rejecting the undirected family cycle.'],
    },
  },
  {
    id: 'intergenerational-consanguineous-union',
    document: document('CASE_INTERGEN', [
      person('G1', 'square'), person('G2', 'circle'), person('B', 'circle'),
      person('BS', 'square'), person('A', 'square'), person('C', 'diamond'),
    ], [
      union('UG', ['G1', 'G2']), union('UB', ['B', 'BS']),
      union('UA', ['A', 'C'], { consanguinity: { status: 'present', sourceRefs: ['S1'] } }),
    ], [
      parent('R1', 'G1', 'B', 'UG'), parent('R2', 'G2', 'B', 'UG'),
      parent('R3', 'G1', 'A', 'UG'), parent('R4', 'G2', 'A', 'UG'),
      parent('R5', 'B', 'C', 'UB'), parent('R6', 'BS', 'C', 'UB'),
    ]),
    expected: {
      people: [['G1', 'square'], ['G2', 'circle'], ['B', 'circle'], ['BS', 'square'], ['A', 'square'], ['C', 'diamond']],
      unions: [['UG', ['G1', 'G2']], ['UB', ['B', 'BS']], ['UA', ['A', 'C']]],
      parentages: [['R1', 'G1', 'B'], ['R2', 'G2', 'B'], ['R3', 'G1', 'A'], ['R4', 'G2', 'A'], ['R5', 'B', 'C'], ['R6', 'BS', 'C']],
      sameRank: [['A', 'B']], consanguineousUnions: ['UA'],
      assertions: ['A union across generations retains ancestry direction and routes around other people.', 'Both consanguinity strokes attach to the supplied glyph boundaries.'],
    },
  },
  {
    id: 'selected-finding-and-missingness',
    document: document('CASE_FINDINGS', [
      person('A', 'square', { findings: [finding('F1', '[Condition A]', 'present'), finding('F2', '[Condition B]', 'absent')] }),
      person('B', 'circle', { findings: [finding('F3', '[Condition A]', 'absent'), finding('F4', '[Condition B]', 'present')] }),
      person('C', 'diamond', { findings: [finding('F5', '[Condition A]', 'uncertain')] }),
      person('D', 'circle', { findings: [finding('F6', '[Condition A]', 'unknown')] }),
      person('E', 'square', { findings: [finding('F7', '[Condition B]', 'present')] }),
      person('F', 'diamond'),
    ], [], [], { shadingFinding: '[Condition A]' }),
    expected: {
      people: [['A', 'square'], ['B', 'circle'], ['C', 'diamond'], ['D', 'circle'], ['E', 'square'], ['F', 'diamond']],
      unions: [], parentages: [], shaded: ['A'], unshaded: ['B', 'C', 'D', 'E', 'F'],
      findingStatuses: [['A', 'present'], ['B', 'absent'], ['C', 'uncertain'], ['D', 'unknown'], ['E', 'not-recorded'], ['F', 'not-recorded']],
      assertions: ['Another present finding does not set the selected condition to present.', 'Unknown, absent, uncertain and no record remain distinct.'],
    },
  },
  {
    id: 'union-alone-implies-no-child',
    document: document('CASE_UNION_ONLY', [person('A', 'diamond'), person('B', 'diamond')], [
      union('U1', ['A', 'B'], { certainty: 'uncertain', consanguinity: { status: 'unknown', sourceRefs: ['S1'] } }),
    ], []),
    expected: {
      people: [['A', 'diamond'], ['B', 'diamond']], unions: [['U1', ['A', 'B']]], parentages: [],
      consanguineousUnions: [], assertions: ['Partnership and unknown consanguinity do not supply children or a double-line assertion.'],
    },
  },
  {
    id: 'sibship-alignment-with-deeper-partner-ancestry',
    document: document('CASE_PARTNER_DEPTH', [
      person('A', 'square'), person('B', 'circle'),
      person('YOUNGER', 'diamond', { birthOrder: 2 }), person('OLDER', 'circle', { birthOrder: 1 }),
      person('D0', 'square'), person('D1', 'circle'), person('D2', 'diamond'), person('D3', 'square'),
    ], [union('U1', ['A', 'B']), union('U2', ['YOUNGER', 'D3'])], [
      parent('R1', 'A', 'YOUNGER', 'U1'), parent('R2', 'B', 'YOUNGER', 'U1'),
      parent('R3', 'A', 'OLDER', 'U1'), parent('R4', 'B', 'OLDER', 'U1'),
      parent('R5', 'D0', 'D1'), parent('R6', 'D1', 'D2'), parent('R7', 'D2', 'D3'),
    ]),
    expected: {
      people: [['A', 'square'], ['B', 'circle'], ['YOUNGER', 'diamond'], ['OLDER', 'circle'], ['D0', 'square'], ['D1', 'circle'], ['D2', 'diamond'], ['D3', 'square']],
      unions: [['U1', ['A', 'B']], ['U2', ['YOUNGER', 'D3']]],
      parentages: [['R1', 'A', 'YOUNGER'], ['R2', 'B', 'YOUNGER'], ['R3', 'A', 'OLDER'], ['R4', 'B', 'OLDER'], ['R5', 'D0', 'D1'], ['R6', 'D1', 'D2'], ['R7', 'D2', 'D3']],
      leftOf: [['OLDER', 'YOUNGER']], sameRank: [['OLDER', 'YOUNGER']],
      assertions: ['A partner with deeper ancestry must not split a complete supplied sibship across generations or erase birth order.'],
    },
  },
  {
    id: 'skipped-generation-with-unrelated-root',
    document: document('CASE_SKIP', [
      person('A', 'circle'), person('B', 'circle'), person('C', 'circle'), person('X', 'circle'),
    ], [], [parent('R1', 'A', 'B'), parent('R2', 'B', 'C'), parent('R3', 'A', 'C')]),
    expected: {
      people: [['A', 'circle'], ['B', 'circle'], ['C', 'circle'], ['X', 'circle']], unions: [],
      parentages: [['R1', 'A', 'B'], ['R2', 'B', 'C'], ['R3', 'A', 'C']],
      individualOrigins: [['R1', 'A'], ['R2', 'B'], ['R3', 'A']],
      assertions: ['A route to an outer lane must clear the unrelated person X and intervening generations.'],
    },
  },
  {
    id: 'legacy-0-1-document',
    document: document('CASE_LEGACY', [person('A', 'square'), person('B', 'circle'), person('C', 'diamond')],
      [union('U1', ['A', 'B'])], [parent('R1', 'A', 'C', 'U1'), parent('R2', 'B', 'C', 'U1')],
      { schemaVersion: '0.1.0', probandId: 'C' }),
    expected: {
      people: [['A', 'square'], ['B', 'circle'], ['C', 'diamond']], unions: [['U1', ['A', 'B']]],
      parentages: [['R1', 'A', 'C'], ['R2', 'B', 'C']], roles: [['C', 'proband']],
      assertions: ['The original contract remains renderable without migration or inferred fields.'],
    },
  },
  {
    id: 'maximum-length-identity-and-unsupplied-order',
    document: document('CASE_LONG_ID', [
      person(longPersonId, 'square', { label: '[Person A]' }), person('CHILD', 'diamond'),
    ], [], [parent('R1', longPersonId, 'CHILD')]),
    expected: {
      people: [[longPersonId, 'square'], ['CHILD', 'diamond']], unions: [],
      parentages: [['R1', longPersonId, 'CHILD']],
      assertions: ['Wrapping a valid 64-character identity and unsupplied-order caption must be accounted for in the person box height.'],
    },
  },
  {
    id: 'unicode-long-labels-and-disconnected-person',
    document: document('CASE_TEXT', [
      person('A', 'square', { label: '[Person A — māori & café Ω] '.repeat(10) }),
      person('B', 'circle', { label: '[Person B: supplied annotation with punctuation, quotes " and ampersand &]' }),
      person('C', 'diamond', { label: '[Person C — disconnected branch]' }),
    ], [], [parent('R1', 'A', 'B')], {
      title: '[Synthetic pedigree] — "Unicode" & plain-text labels',
      description: 'Labels are text. The separate person has no supplied relationships.',
    }),
    expected: {
      people: [['A', 'square'], ['B', 'circle'], ['C', 'diamond']], unions: [], parentages: [['R1', 'A', 'B']],
      assertions: ['All labels remain complete in accessible output.', 'Disconnected people are retained.', 'Visible labels must remain inside the canvas.'],
    },
  },
]);

const unsupportedBase = () => document('CASE_UNSUPPORTED', [person('A', 'square')], [], []);
export const INVALID_DOMAIN_CASES = freeze([
  { id: 'unsupported-twin-group', document: { ...unsupportedBase(), twins: [{ memberIds: ['A'], zygosity: 'unknown' }] }, path: '/twins' },
  { id: 'unsupported-adoption', document: { ...unsupportedBase(), adoptions: [{ childId: 'A' }] }, path: '/adoptions' },
  { id: 'unsupported-assisted-reproduction', document: { ...unsupportedBase(), reproductiveEvents: [{ carrierId: 'A' }] }, path: '/reproductiveEvents' },
]);
