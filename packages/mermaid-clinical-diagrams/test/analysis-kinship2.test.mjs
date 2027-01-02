import assert from 'node:assert/strict';
import test from 'node:test';
import { projectPedigreeForKinship2 as project, createKinship2Request as request, acceptKinship2Result as accept, pedigreeInverseLimit, PedigreeAnalysisError } from '../src/analysis-kinship2.mjs';
import { extendedDocument as doc, extendedPerson as person, extendedRelation as edge } from './expanded-domain-cases.mjs';
const assumptions = { inheritance: 'diploid-autosomal', founderAssumption: 'unrelated-noninbred' };
const mappings = { ...assumptions, sexByPerson: { A: 'male', B: 'female', C: 'unknown' } };
const family = () => doc('F', ['A', 'B', 'C'].map(id => person(id)), { parentages: [edge('AC', 'A', 'C', { role: 'paternal' }), edge('BC', 'B', 'C', { role: 'maternal' })] });
const code = expected => e => e instanceof PedigreeAnalysisError && e.diagnostics.some(d => d.code === expected);
test('analytical projection needs explicit assumptions and source admission', () => {
  for (const opts of [undefined, {}, { ...assumptions, inheritance: 'X' }, { ...assumptions, founderAssumption: 'inferred' }, { ...assumptions, ignore: true }]) assert.throws(() => project(family(), opts), PedigreeAnalysisError);
  const clinical = family(); clinical.dataClassification = 'clinical'; clinical.sources[0].kind = 'supplied-record';
  assert.throws(() => project(clinical, assumptions), code('INVALID_CANONICAL_SOURCE'));
  const calls = []; project(clinical, { ...assumptions, admission: { authority: '[Test]', purpose: '[Test]', authorize: (_, c) => { calls.push(c.operation); return true; } } });
  assert.deepEqual(calls, ['export']);
});
test('only explicit nuclear genetic assertions enter the DAG and canonical source stays intact', () => {
  const source = family(); source.persons.push(person('SOCIAL'), person('G'), person('M'));
  source.parentages.push(edge('SOC', 'SOCIAL', 'C', { kind: 'social' }), edge('GES', 'G', 'C', { kind: 'gestational', gestationalRole: 'carrier' }), edge('MIT', 'M', 'C', { contribution: 'mitochondrial' }));
  source.unions.push({ id: 'U', memberIds: ['SOCIAL', 'G'], certainty: 'reported', sourceRefs: ['S'] });
  const before = structuredClone(source); const result = project(source, assumptions);
  assert.deepEqual(result.edges.map(e => e.id), ['AC', 'BC']); assert.deepEqual(result.excludedAssertions.map(e => e.reason), ['non-genetic-assertion', 'non-genetic-assertion', 'non-autosomal-contribution']);
  assert.deepEqual(source, before); result.canonicalSource.persons[0].label = '[Edited report]'; assert.deepEqual(source, before);
  assert.equal(result.ids.indexOf('C') > result.ids.indexOf('A'), true);
  source.parentages = source.parentages.filter(e => e.kind !== 'genetic'); assert.equal(project(source, assumptions).edges.length, 0);
});
test('uncertainty, missing parent, unsupported contribution and aggregate identities abstain', () => {
  const uncertain = family(); uncertain.parentages[0].certainty = 'uncertain'; assert.throws(() => project(uncertain, assumptions), code('UNRESOLVED_GENETIC_ASSERTION'));
  const missing = family(); missing.parentages[0].parentId = null; missing.parentages[0].certainty = 'unknown'; assert.throws(() => project(missing, assumptions), code('UNKNOWN_GENETIC_PARENT'));
  const single = family(); single.parentages.pop(); assert.throws(() => project(single, assumptions), code('INCOMPLETE_DIPLOID_PARENTAGE'));
  const embryo = family(); embryo.parentages[0].contribution = 'embryo'; assert.throws(() => project(embryo, assumptions), code('UNSUPPORTED_GENETIC_CONTRIBUTION'));
  const group = doc('F', [person('A', 'diamond', { groupCount: { value: 3, sourceRefs: ['S'] } })]); assert.throws(() => project(group, assumptions), code('AGGREGATE_NOT_INDIVIDUAL'));
});
test('hypothesis selection is explicit, conditional and source preserving', () => {
  const source = family(); source.parentageHypotheses = [{ id: 'H1', label: '[Scenario 1]', sourceRefs: ['S'] }, { id: 'H2', label: '[Scenario 2]', sourceRefs: ['S'] }];
  source.parentages[0].hypothesisId = 'H1'; source.parentages[0].certainty = 'uncertain';
  source.parentages.push(edge('ALT', 'A', 'C', { hypothesisId: 'H2', certainty: 'uncertain' }));
  assert.throws(() => project(source, assumptions), code('UNRESOLVED_HYPOTHESES'));
  assert.throws(() => project(source, { ...assumptions, hypothesisId: 'BOGUS' }), code('UNKNOWN_HYPOTHESIS'));
  const result = project(source, { ...assumptions, hypothesisId: 'H1' });
  assert.equal(result.selectedHypothesis, 'H1'); assert.equal(result.edges[0].certainty, 'uncertain');
  assert.equal(result.excludedAssertions[0].assertion.id, 'ALT'); assert.equal(source.parentages.length, 3);
});
test('directed cycles fail, while consanguineous reconnection remains valid', () => {
  const source = family(); source.parentages.push(edge('CA', 'C', 'A')); assert.throws(() => project(source, assumptions), /DIRECTED_PARENTAGE_CYCLE/u);
  const reconnection = doc('F', ['A', 'B', 'C', 'D', 'E'].map(id => person(id)), { parentages: [edge('AC', 'A', 'C'), edge('BC', 'B', 'C'), edge('AD', 'A', 'D'), edge('BD', 'B', 'D'), edge('CE', 'C', 'E'), edge('DE', 'D', 'E')] });
  assert.deepEqual(project(reconnection, assumptions).ids, ['A', 'B', 'C', 'D', 'E']);
});
test('explicit MZ sharing is preserved and unknown zygosity is never DZ', () => {
  const source = family(); source.persons.push(person('D')); source.parentages.push(edge('AD', 'A', 'D'), edge('BD', 'B', 'D'));
  source.multipleBirths = [{ id: 'MZ', memberIds: ['C', 'D'], zygosity: 'monozygotic', sourceRefs: ['S'] }];
  assert.deepEqual(project(source, assumptions).monozygoticGroups, [['C', 'D']]);
  source.multipleBirths[0].zygosity = 'unknown'; assert.throws(() => project(source, assumptions), code('UNKNOWN_ZYGOSITY'));
  source.multipleBirths[0].zygosity = 'dizygotic'; assert.deepEqual(project(source, assumptions).monozygoticGroups, []);
});
test('kinship2 restrictions never invent parental slots or sex', () => {
  const source = family(); const result = request(source, mappings);
  assert.deepEqual(result.rows, [{ id: 'A', father: null, mother: null, sex: 1 }, { id: 'B', father: null, mother: null, sex: 2 }, { id: 'C', father: 'A', mother: 'B', sex: 3 }]);
  assert.ok(source.persons.every(p => p.gender === undefined && p.sexAssignedAtBirth === undefined));
  for (const opts of [{ ...assumptions }, { ...mappings, sexByPerson: { A: 'unknown', B: 'female', C: 'unknown' } }, { ...mappings, sexByPerson: { ...mappings.sexByPerson, X: 'male' } },
    { ...mappings, parentSlots: { C: { paternal: 'B', maternal: 'A' } } }, { ...mappings, parentSlots: { A: { paternal: 'B', maternal: 'C' } } }]) assert.throws(() => request(source, opts), PedigreeAnalysisError);
  const neutral = family(); for (const e of neutral.parentages) delete e.role;
  assert.throws(() => request(neutral, mappings), code('EXPLICIT_ENGINE_MAPPING_REQUIRED'));
  assert.equal(request(neutral, { ...mappings, parentSlots: { C: { paternal: 'A', maternal: 'B' } } }).rows[2].father, 'A');
  assert.throws(() => request(doc('F', [person('A')]), { ...assumptions, sexByPerson: { A: 'unknown' } }), code('KINSHIP2_ALL_UNKNOWN_SEX'));
});
const result = () => ({ requestIdentity: request(family(), mappings).requestIdentity, ids: ['A', 'B', 'C'], kinship: [[0.5, 0, 0.25], [0, 0.5, 0.25], [0.25, 0.25, 0.5]], engine: { name: 'kinship2', version: '1.9.6.2', source: '[Supplied synthetic test result; not an executed comparator]' } });
test('engine results align by identity and retain estimand/convention limitations', () => {
  const supplied = result(); const accepted = accept(family(), mappings, supplied);
  assert.deepEqual(accepted.inbreeding, [0, 0, 0]); assert.equal(accepted.additiveRelationship[0][2], 0.5);
  assert.equal(accepted.validation, 'request-identity-shape-conventions-only');
  const reversed = { ...supplied, ids: [...supplied.ids].reverse(), kinship: [...supplied.kinship].reverse().map(row => [...row].reverse()) };
  assert.deepEqual(accept(family(), mappings, reversed).kinship, supplied.kinship);
  for (const change of [x => x.ids[0] = 'Z', x => x.ids[0] = 'B', x => x.kinship[0][0] = NaN, x => x.kinship[0][0] = 0.2,
    x => x.kinship[0][1] = 0.1, x => x.kinship[0].pop(), x => x.kinship[0][0] = 1.2, x => x.engine.version = '', x => x.engine.name = 'other']) {
    const bad = result(); change(bad); assert.throws(() => accept(family(), mappings, bad), PedigreeAnalysisError);
  }
});
test('matrix/image/genotype inverse is explicitly non-identifiable', () => {
  for (const input of ['kinship-matrix', 'genotype-matrix', 'image']) assert.equal(pedigreeInverseLimit(input).code, 'NON_IDENTIFIABLE_INVERSE');
  assert.throws(() => pedigreeInverseLimit('guess'), code('UNSUPPORTED_INVERSE_INPUT'));
  const parentChildObserved = [[0.5, 0.25], [0.25, 0.5]];
  const siblingObserved = [[0.5, 0.25], [0.25, 0.5]];
  assert.deepEqual(parentChildObserved, siblingObserved, 'Observed pair submatrices cannot distinguish direction or omitted ancestors.');
});
test('independent review: matrix is bound to the requested graph and scenario', () => {
  const old = { ...result(), requestIdentity: request(family(), mappings).requestIdentity };
  const changed = family(); changed.parentages = [];
  assert.throws(() => accept(changed, mappings, old), code('ENGINE_REQUEST_MISMATCH'));
});
test('independent review: MZ founders cannot also be unrelated model founders', () => {
  const source = doc('F', [person('A'), person('B')], { multipleBirths: [{ id: 'MZ', memberIds: ['A', 'B'], zygosity: 'monozygotic', sourceRefs: ['S'] }] });
  assert.throws(() => project(source, assumptions), code('MZ_FOUNDER_ASSUMPTION_CONFLICT'));
});
test('independent review: explicit malformed engine mappings are not absent mappings', () => {
  for (const value of [null, [], {}, { paternal: null, maternal: null }, { paternal: 'A' }, { paternal: 0, maternal: 'B' }]) {
    assert.throws(() => request(family(), { ...mappings, parentSlots: { C: value } }), code('INVALID_ENGINE_PARENT_SLOTS'));
  }
});
test('independent review: supplied falsy hypotheses are invalid selections', () => {
  for (const hypothesisId of [0, false, '', null, undefined]) assert.throws(() => project(family(), { ...assumptions, hypothesisId }), code('UNKNOWN_HYPOTHESIS'));
});
