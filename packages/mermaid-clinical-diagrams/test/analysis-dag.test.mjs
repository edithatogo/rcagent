import assert from 'node:assert/strict';
import { test } from 'node:test';
import { projectPedigreeAnalysis } from '../src/analysis-dag.mjs';
import { deserializePedigree, serializePedigree } from '../src/interchange.mjs';
import { validatePedigree } from '../src/pedigree.mjs';
import { extendedDocument as family, extendedPerson as person, extendedRelation as relation } from './expanded-domain-cases.mjs';

const assumptions = { inheritance: 'diploid-autosomal', founders: 'unrelated-noninbred', missingParents: 'unrelated-unobserved' };
const options = { assumptions, allowLoss: true };
const trio = () => family('TRIO', ['CHILD', 'MOTHER', 'FATHER'].map(id => person(id)), {
  parentages: [relation('MATERNAL', 'MOTHER', 'CHILD', { role: 'maternal' }), relation('PATERNAL', 'FATHER', 'CHILD', { role: 'paternal' })],
});
const fails = (document, settings, code) => assert.throws(() => projectPedigreeAnalysis(document, settings), error => error.diagnostics?.some(item => item.code === code));

test('analytical projection preserves exact IDs, source relations and independent topological order', () => {
  const document = trio(); const original = structuredClone(document);
  const result = projectPedigreeAnalysis(document, options);
  assert.equal(result.profileId, 'autosomal-dag-v1');
  assert.equal(result.profileVersion, '1.0.0');
  assert.deepEqual(result.rows.map(row => row.individualId), ['FATHER', 'MOTHER', 'CHILD']);
  assert.deepEqual(result.rows[2], { individualId: 'CHILD', paternalId: 'FATHER', maternalId: 'MOTHER', sex: 'unknown', sourceParentageIds: ['MATERNAL', 'PATERNAL'] });
  assert.equal(result.lossless, false);
  assert.deepEqual(result.assumptions, assumptions);
  assert.deepEqual(document, original);
  assert.deepEqual(deserializePedigree(serializePedigree(result.retainedSource)), original);
  result.retainedSource.persons[0].label = '[Independent copy]';
  assert.deepEqual(document, original);
});

test('unions, shapes and sex cannot invent parent roles or parentage', () => {
  const document = trio(); delete document.parentages[0].role; delete document.parentages[1].role;
  document.persons[1].displaySymbol = 'circle'; document.persons[2].displaySymbol = 'square';
  fails(document, options, 'PARENT_SLOT_MAPPING_REQUIRED');
  const result = projectPedigreeAnalysis(document, { ...options, parentSlots: { CHILD: { paternal: 'FATHER', maternal: 'MOTHER' } } });
  assert.equal(result.rows[2].paternalId, 'FATHER');
  document.parentages = [];
  document.unions = [{ id: 'U', memberIds: ['MOTHER', 'FATHER'], certainty: 'reported', sourceRefs: ['S'] }];
  assert.ok(projectPedigreeAnalysis(document, options).rows.every(row => row.paternalId === null && row.maternalId === null));
});

test('an aggregate sibling glyph cannot become one analytical individual', () => {
  for (const value of [4, null]) {
    const document = family('AGGREGATE', [person('PARENT'), person('GROUP', 'diamond', { groupCount: { value, sourceRefs: ['S'] } })], {
      parentages: [relation('PG', 'PARENT', 'GROUP', { role: 'paternal' })],
    });
    const original = structuredClone(document);
    assert.equal(validatePedigree(document).valid, true);
    assert.throws(() => projectPedigreeAnalysis(document, options), error => error.diagnostics?.some(item => item.code === 'UNSUPPORTED_AGGREGATE_IDENTITY' && item.path === '/persons/1/groupCount'));
    assert.deepEqual(document, original);
  }
});

test('analytical modelling assumptions and loss acknowledgement are mandatory', () => {
  fails(trio(), {}, 'ANALYTICAL_ASSUMPTIONS_REQUIRED');
  for (const changed of [{ inheritance: 'x-linked' }, { founders: 'inbred' }, { missingParents: 'known-absent' }, { extra: true }]) {
    fails(trio(), { ...options, assumptions: { ...assumptions, ...changed } }, 'UNSUPPORTED_ANALYTICAL_ASSUMPTIONS');
  }
  fails(trio(), { assumptions }, 'ANALYTICAL_LOSS_ACKNOWLEDGEMENT_REQUIRED');
  assert.ok(projectPedigreeAnalysis(trio(), options).losses.length > 0);
});

test('non-genetic and mitochondrial assertions never enter an autosomal inheritance graph', () => {
  const document = trio(); document.persons.push(person('SOCIAL'), person('GESTATION'), person('MITO'));
  document.parentages.push(relation('SOCIAL_EDGE', 'SOCIAL', 'CHILD', { kind: 'social' }), relation('GESTATIONAL_EDGE', 'GESTATION', 'CHILD', { kind: 'gestational', gestationalRole: 'carrier' }), relation('MITO_EDGE', 'MITO', 'CHILD', { contribution: 'mitochondrial' }));
  const result = projectPedigreeAnalysis(document, options);
  assert.deepEqual(result.rows.find(row => row.individualId === 'CHILD').sourceParentageIds, ['MATERNAL', 'PATERNAL']);
  assert.deepEqual(result.excludedAssertions.map(item => item.sourceId), ['SOCIAL_EDGE', 'GESTATIONAL_EDGE', 'MITO_EDGE']);
  assert.ok(result.excludedAssertions.every(item => item.path.startsWith('/parentages/')));
  assert.equal(result.retainedSource.parentages.length, 5);
});

test('uncertain base parents and embryo contributors require a different analytical profile', () => {
  const uncertain = trio(); uncertain.parentages[0].certainty = 'uncertain';
  fails(uncertain, options, 'UNRESOLVED_GENETIC_PARENTAGE');
  const embryo = trio(); embryo.parentages[0].contribution = 'embryo';
  fails(embryo, options, 'UNSUPPORTED_GENETIC_CONTRIBUTION');
  const three = trio(); three.persons.push(person('THIRD')); three.parentages.push(relation('THIRD_EDGE', 'THIRD', 'CHILD'));
  fails(three, options, 'UNSUPPORTED_AUTOSOMAL_ARITY');
});

test('a hypothesis must be selected or excluded explicitly and retains source uncertainty', () => {
  const document = trio(); document.persons.push(person('ALTERNATIVE'));
  document.parentageHypotheses = [{ id: 'H', label: '[Alternative]', sourceRefs: ['S'] }];
  document.parentages[1].hypothesisId = 'H'; document.parentages[1].certainty = 'uncertain';
  fails(document, options, 'HYPOTHESIS_SELECTION_REQUIRED');
  fails(document, { ...options, hypothesisId: undefined }, 'HYPOTHESIS_SELECTION_REQUIRED');
  fails(document, { ...options, hypothesisId: 'UNKNOWN' }, 'UNKNOWN_ANALYTICAL_HYPOTHESIS');
  const base = projectPedigreeAnalysis(document, { ...options, hypothesisId: null });
  assert.equal(base.rows.find(row => row.individualId === 'CHILD').paternalId, null);
  assert.equal(base.excludedAssertions[0].sourceId, 'PATERNAL');
  const scenario = projectPedigreeAnalysis(document, { ...options, hypothesisId: 'H' });
  assert.equal(scenario.rows.find(row => row.individualId === 'CHILD').paternalId, 'FATHER');
  assert.equal(scenario.scenarioId, 'H');
  assert.equal(scenario.retainedSource.parentages[1].certainty, 'uncertain');
  assert.equal(scenario.conditionalAssertions[0].sourceId, 'PATERNAL');
});

test('the analytical loss ledger retains unspecified roles and unmapped external sex', () => {
  const document = trio();
  document.parentages.forEach(edge => { edge.role = 'unspecified'; });
  const result = projectPedigreeAnalysis(document, { ...options, parentSlots: { CHILD: { paternal: 'FATHER', maternal: 'MOTHER' } } });
  for (const index of [0, 1]) assert.ok(result.losses.some(loss => loss.path === `/parentages/${index}/role`), 'A caller-selected role must not erase source ambiguity');
  assert.equal(result.losses.filter(loss => loss.code === 'UNMAPPED_EXTERNAL_SEX').length, 3);
  const mapped = projectPedigreeAnalysis(trio(), { ...options, sexByPerson: { CHILD: 'unknown', MOTHER: 'female', FATHER: 'male' } });
  assert.equal(mapped.losses.some(loss => loss.code === 'UNMAPPED_EXTERNAL_SEX'), false);
  assert.equal(mapped.losses.some(loss => /^\/parentages\/\d+\/role$/u.test(loss.path)), false);
});

test('unknown-parent slots remain unrepresented and distinguish recorded from missing source', () => {
  const document = trio(); document.parentages[0].parentId = null; document.parentages[0].certainty = 'unknown';
  const result = projectPedigreeAnalysis(document, options);
  const child = result.rows.find(row => row.individualId === 'CHILD');
  assert.equal(child.maternalId, null);
  assert.deepEqual(child.sourceParentageIds, ['MATERNAL', 'PATERNAL']);
  assert.equal(result.retainedSource.parentages[0].parentId, null);
});

test('conflicting, omitted or invented mapped slots are rejected', () => {
  for (const parentSlots of [
    { CHILD: { maternal: 'FATHER', paternal: 'MOTHER' } },
    { CHILD: { maternal: null } },
    { CHILD: { maternal: 'CHILD' } },
    { UNKNOWN: { paternal: 'FATHER' } },
    { CHILD: { extra: 'FATHER' } },
  ]) assert.throws(() => projectPedigreeAnalysis(trio(), { ...options, parentSlots }));
});

test('consanguineous reconnection is supported when ancestry is explicit', () => {
  const document = family('CONSANGUINEOUS', ['A', 'B', 'C', 'D', 'E', 'F', 'G'].map(id => person(id)), {
    unions: [{ id: 'U', memberIds: ['E', 'F'], certainty: 'reported', consanguinity: { status: 'present', sourceRefs: ['S'] }, sourceRefs: ['S'] }],
    parentages: [relation('AC', 'A', 'C', { role: 'paternal' }), relation('AD', 'A', 'D', { role: 'paternal' }), relation('CE', 'C', 'E', { role: 'paternal' }), relation('DF', 'D', 'F', { role: 'paternal' }), relation('EG', 'E', 'G', { role: 'paternal' }), relation('FG', 'F', 'G', { role: 'maternal' })],
  });
  const result = projectPedigreeAnalysis(document, options);
  assert.equal(result.rows.at(-1).individualId, 'G');
  const unresolved = trio(); unresolved.unions = [{ id: 'U', memberIds: ['MOTHER', 'FATHER'], certainty: 'reported', consanguinity: { status: 'present', sourceRefs: ['S'] }, sourceRefs: ['S'] }];
  fails(unresolved, options, 'UNRESOLVED_CONSANGUINITY');
});

test('directed cycles are rejected by the canonical validator before analysis', () => {
  const document = trio(); document.parentages.push(relation('CYCLE', 'CHILD', 'MOTHER'));
  fails(document, options, 'DIRECTED_PARENTAGE_CYCLE');
});

test('monozygotic groups and caller sex mappings are preserved, never computed', () => {
  const document = trio(); document.persons.push(person('TWIN'));
  document.parentages.push(relation('MATERNAL_TWIN', 'MOTHER', 'TWIN', { role: 'maternal' }), relation('PATERNAL_TWIN', 'FATHER', 'TWIN', { role: 'paternal' }));
  document.multipleBirths = [{ id: 'TWINS', memberIds: ['CHILD', 'TWIN'], zygosity: 'monozygotic', sourceRefs: ['S'] }];
  const result = projectPedigreeAnalysis(document, { ...options, sexByPerson: { CHILD: 'female', TWIN: 'female' } });
  assert.deepEqual(result.monozygoticGroups, [{ id: 'TWINS', memberIds: ['CHILD', 'TWIN'], sourceRefs: ['S'] }]);
  assert.equal(result.rows.find(row => row.individualId === 'TWIN').sex, 'female');
  assert.equal(projectPedigreeAnalysis(document, options).rows.find(row => row.individualId === 'TWIN').sex, 'unknown');
  document.multipleBirths[0].zygosity = 'unknown';
  fails(document, options, 'UNRESOLVED_ZYGOSITY');
});

test('mono-zygotic siblings cannot silently use discordant parents', () => {
  const document = family('MZ', ['A', 'B', 'C'].map(id => person(id)), { parentages: [relation('AC', 'A', 'C', { role: 'paternal' })], multipleBirths: [{ id: 'TWINS', memberIds: ['B', 'C'], zygosity: 'monozygotic', sourceRefs: ['S'] }] });
  fails(document, options, 'INCOMPATIBLE_MZ_PARENTAGE');
});

test('mixed births preserve each disjoint monozygotic subgroup and its identity', () => {
  const document = family('MIXED', ['A', 'B', 'C', 'D', 'G', 'H'].map(id => person(id)), {
    parentages: ['A', 'B', 'C', 'D'].flatMap(id => [relation(`G${id}`, 'G', id, { role: 'paternal' }), relation(`H${id}`, 'H', id, { role: 'maternal' })]),
    multipleBirths: [{ id: 'M', memberIds: ['A', 'B', 'C', 'D'], zygosity: 'mixed', monozygoticSubgroups: [['A', 'B'], ['C', 'D']], sourceRefs: ['S'] }],
  });
  assert.deepEqual(projectPedigreeAnalysis(document, options).monozygoticGroups, [
    { id: 'M', memberIds: ['A', 'B'], sourceRefs: ['S'], subgroupIndex: 0 },
    { id: 'M', memberIds: ['C', 'D'], sourceRefs: ['S'], subgroupIndex: 1 },
  ]);
});

test('permutations leave rows and parent identities invariant', () => {
  const document = trio(); const original = projectPedigreeAnalysis(document, options);
  document.persons.reverse(); document.parentages.reverse();
  assert.deepEqual(projectPedigreeAnalysis(document, options).rows, original.rows);
});

test('clinical analytical output requires export admission, never validate-only permission', () => {
  const document = trio(); document.dataClassification = 'clinical'; document.sources[0].kind = 'supplied-record';
  fails(document, options, 'CLINICAL_ADMISSION_REQUIRED');
  const validateOnly = { authority: '[Host]', purpose: '[QA]', authorize: (source, context) => context.operation === 'validate' };
  fails(document, { ...options, admission: validateOnly }, 'CLINICAL_ADMISSION_DENIED');
  const operations = [];
  const admission = { ...validateOnly, authorize: (source, context) => { operations.push(context.operation); return context.operation === 'export'; } };
  assert.equal(projectPedigreeAnalysis(document, { ...options, admission }).retainedSource.dataClassification, 'clinical');
  assert.ok(operations.length > 0 && operations.every(operation => operation === 'export'));
});

test('unsupported analytical options and matrix/image inverses fail explicitly', () => {
  for (const settings of [null, [], { ...options, inferParents: true }, { ...options, allowLoss: 'true' }, { ...options, assumptions: null }]) assert.throws(() => projectPedigreeAnalysis(trio(), settings));
  for (const input of [[[0.5, 0.25], [0.25, 0.5]], '<svg/>', null]) assert.throws(() => projectPedigreeAnalysis(input, options));
});
