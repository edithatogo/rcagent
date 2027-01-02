import assert from 'node:assert/strict';
import test from 'node:test';
import { assessPedigreeConformance as assess, PedigreeConformanceError, PEDIGREE_NOTATION_PROFILE } from '../src/conformance.mjs';
import { extendedDocument as doc, extendedPerson as person, extendedRelation as edge, EXPANDED_DOMAIN_CASES } from './expanded-domain-cases.mjs';

const gender = (value, status = 'reported') => ({ status, ...(status === 'reported' ? { value } : {}), sourceRefs: ['S'] });
const finding = status => ({ id: 'F', conditionId: 'K', label: '[Synthetic condition]', status, sourceRefs: ['S'] });
const one = (extra = {}) => doc('FAMILY', [person('P', 'circle', { gender: gender('woman'), ...extra })], {
  conditions: [{ id: 'K', label: '[Synthetic condition]', sourceRefs: ['S'] }], shadingConditions: ['K'], probandId: 'P', consultandId: 'P',
});
const rules = (result, ruleId) => result.diagnostics.filter(d => d.ruleId === ruleId);
const check = (document, options) => {
  const before = JSON.stringify(document);
  const result = assess(document, options);
  assert.equal(JSON.stringify(document), before);
  for (const d of result.diagnostics) {
    assert.equal(d.profileId, result.profileId); assert.equal(d.profileRevision, result.profileRevision);
    for (const key of ['requirementId', 'ruleId', 'sourceId', 'sourceEdition', 'sourceUrl', 'sourceLocator', 'path', 'state', 'severity', 'reason']) assert.ok(d[key], key);
    assert.ok(Object.hasOwn(d, 'observed')); assert.ok(Object.hasOwn(d, 'expected'));
    assert.equal(d.lossAction, 'preserve-source');
  }
  assert.equal(result.clinicalTruth, 'not-assessed'); assert.equal(result.renderedGeometry, 'not-assessed');
  return result;
};

test('N01 woman/circle versus square preserves contradictory identity', () => {
  const source = one(); assert.equal(rules(check(source), 'N01')[0].state, 'conformant');
  source.persons[0].displaySymbol = 'square';
  const report = check(source); assert.equal(rules(report, 'N01')[0].state, 'violation');
  rules(report, 'N01')[0].observed.gender.value = 'changed report';
  assert.equal(source.persons[0].gender.value, 'woman'); assert.equal(source.persons[0].displaySymbol, 'square');
});
test('N01 unknown and unmapped literal gender never infer identity', () => {
  for (const [value, symbol, expected] of [
    [gender('', 'unknown'), 'diamond', 'conformant'], [gender('', 'unknown'), 'square', 'violation'],
    [gender('[Supplied literal identity]'), 'square', 'ambiguous'], [gender('', 'not-recorded'), 'circle', 'ambiguous'],
    [gender('man'), 'square', 'conformant'], [gender('nonbinary'), 'diamond', 'conformant'],
  ]) assert.equal(rules(check(doc('FAMILY', [person('P', symbol, { gender: value })])), 'N01')[0].state, expected);
  const source = doc('FAMILY', [person('P', 'circle', { sexAssignedAtBirth: gender('female') })]);
  assert.equal(rules(check(source), 'N01')[0].state, 'ambiguous'); assert.equal(source.persons[0].gender, undefined);
});
test('N03 selected proband affectedness and N04 consultand are independent', () => {
  for (const [status, expected] of [['present', 'conformant'], ['absent', 'violation'], ['unknown', 'ambiguous'], ['uncertain', 'ambiguous']]) {
    const source = one({ findings: [finding(status)] });
    const result = check(source, { probandConditionId: 'K' });
    assert.equal(rules(result, 'N03')[0].state, expected); assert.equal(rules(result, 'N04')[0].state, 'conformant');
    assert.equal(rules(check(source), 'N03')[0].state, 'ambiguous', 'No condition automatically selected');
  }
  assert.equal(rules(check(one(), { probandConditionId: 'K' }), 'N03')[0].observed.status, 'unrecorded');
});
test('N05 absence, unknown, uncertainty and unrecorded remain distinguishable', () => {
  for (const status of ['present', 'absent', 'unknown', 'uncertain', 'unrecorded']) {
    const source = one(status === 'unrecorded' ? {} : { findings: [finding(status)] });
    assert.equal(rules(check(source), 'N05')[0].observed.status, status);
  }
  const legacy = one({ findings: [finding('absent')] }); delete legacy.shadingConditions; legacy.shadingFinding = '[Synthetic condition]';
  assert.equal(rules(check(legacy), 'N05')[0].observed.status, 'absent');
});
test('N06 carrier state cannot certify its rendered pattern', () => {
  const result = check(one({ findings: [{ ...finding('present'), carrierStatus: 'carrier', clinicalStatus: 'asymptomatic' }] }));
  assert.equal(rules(result, 'N06')[0].state, 'partial');
});
test('N07 G requires explicit carrier status; N08 donation is explicit', () => {
  for (const [role, expected] of [['carrier', 'conformant'], ['unknown', 'ambiguous'], [undefined, 'ambiguous']]) {
    const source = doc('FAMILY', ['G', 'D', 'I', 'C'].map(id => person(id)), { parentages: [
      edge('GEST', 'G', 'C', { kind: 'gestational', ...(role ? { gestationalRole: role } : {}) }),
      edge('GEN', 'D', 'C', { donor: true, contribution: 'oocyte' }), edge('INT', 'I', 'C', { kind: 'social' }),
    ] });
    const result = check(source); assert.equal(rules(result, 'N07')[0].state, expected);
    assert.equal(rules(result, 'N08').length, 1); assert.equal(rules(result, 'N08')[0].observed.donor, true);
    assert.equal(rules(result, 'N09').find(d => d.path === '/parentages/2').state, 'unsupported');
  }
});
test('N09-N12 retain typed relations, hypotheses, MZ membership and outcomes', () => {
  const expected = new Set();
  for (const fixture of EXPANDED_DOMAIN_CASES) {
    const result = check(fixture.document);
    for (const item of result.diagnostics) expected.add(item.state);
  }
  assert.ok(expected.has('ambiguous')); assert.ok(expected.has('partial')); assert.ok(expected.has('unsupported'));
  const source = doc('FAMILY', [person('A'), person('B'), person('C')], {
    multipleBirths: [{ id: 'T', memberIds: ['A', 'B', 'C'], zygosity: 'mixed', monozygoticSubgroups: [['A', 'C']], sourceRefs: ['S'] }],
  });
  assert.deepEqual(rules(check(source), 'N10')[0].observed.monozygoticSubgroups, [['A', 'C']]);
  source.multipleBirths[0] = { id: 'T', memberIds: ['A', 'B'], zygosity: 'unknown', sourceRefs: ['S'] };
  assert.equal(rules(check(source), 'N10')[0].state, 'ambiguous'); assert.equal(source.multipleBirths[0].zygosity, 'unknown');
});
test('N13-N14 seven-state exact-profile diagnostic contract', () => {
  const seen = new Set();
  for (const fixture of EXPANDED_DOMAIN_CASES) for (const d of check(fixture.document).diagnostics) seen.add(d.state);
  for (const d of check(one({ displaySymbol: 'square', findings: [finding('present')] }), { probandConditionId: 'K', requestedCapabilities: ['legal-parentage', 'source-assertions', 'rendered-geometry', 'clinical-truth'] }).diagnostics) seen.add(d.state);
  assert.deepEqual([...seen].sort(), ['conformant', 'partial', 'unsupported', 'ambiguous', 'inapplicable', 'violation', 'not-assessed'].sort());
  assert.equal(check(one(), { profile: 'unimplemented' }).state, 'unsupported');
  assert.equal(check(one(), { revision: 2 }).state, 'unsupported');
  assert.deepEqual(PEDIGREE_NOTATION_PROFILE, { id: 'nsgc-2025corr-source-assertions', revision: 1 });
});
test('invalid inputs/options fail before diagnostics disclose source', () => {
  for (const options of [null, [], { ignored: true }, { revision: 0 }, { profile: 4 }, { requestedCapabilities: 'all' }, { requestedCapabilities: [''] }, { probandConditionId: 'MISSING' }]) assert.throws(() => assess(one(), options), PedigreeConformanceError);
  assert.throws(() => assess({}), /Canonical validity/u);
  const clinical = one(); clinical.dataClassification = 'clinical'; clinical.sources[0].kind = 'supplied-record';
  assert.throws(() => assess(clinical), /admission/u);
  const calls = [];
  check(clinical, { admission: { authority: '[Synthetic authority]', purpose: '[Synthetic boundary test]', authorize: (_, context) => { calls.push(context.operation); return true; } } });
  assert.deepEqual(calls, ['export']);
});
