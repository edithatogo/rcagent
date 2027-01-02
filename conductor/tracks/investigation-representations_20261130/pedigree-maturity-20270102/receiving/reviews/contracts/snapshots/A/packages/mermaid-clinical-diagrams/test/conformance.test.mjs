import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { assessPedigreeConformance } from '../src/conformance.mjs';
import { validatePedigree } from '../src/pedigree.mjs';
import { extendedDocument as family, extendedPerson as person, extendedRelation as relation } from './expanded-domain-cases.mjs';

const known = value => ({ status: 'reported', value, sourceRefs: ['S'] });
const single = () => family('NOTATION', [person('A', 'circle', { gender: known('woman') })]);
const row = (result, id, path) => result.results.find(item => item.requirementId === id && (path === undefined || item.path === path));
const conditionCase = status => family('FOCUS', [person('A', 'diamond', {
  ...(status ? { findings: [{ id: 'F', label: '[Condition]', conditionId: 'C', status, sourceRefs: ['S'] }] } : {}),
})], { probandId: 'A', consultandId: 'A', conditions: [{ id: 'C', label: '[Condition]', sourceRefs: ['S'] }], shadingConditions: ['C'] });

test('notation profile has independently frozen source and requirement bindings', () => {
  const profile = JSON.parse(readFileSync(new URL('../qualification/notation-profile-v1.json', import.meta.url)));
  assert.equal(profile.version, '1.0.0');
  assert.deepEqual(profile.states, ['conformant', 'partial', 'unsupported', 'ambiguous', 'inapplicable', 'violation', 'not-assessed']);
  assert.deepEqual(profile.rules.map(item => item.id), ['NP-STRUCTURE', 'NP-GENDER', 'NP-ASSIGNED-SEX', 'NP-PROBAND', 'NP-CONSULTAND', 'NP-FINDING', 'NP-CARRIER', 'NP-GESTATION', 'NP-DONOR', 'NP-OUTCOME', 'NP-EXTENSION', 'NP-GEOMETRY']);
  assert.equal(profile.sources.nsgc2025.doi, '10.1002/jgc4.2020');
  assert.equal(profile.sources.nsgc2022.doi, '10.1002/jgc4.1621');
  assert.equal(profile.sources.nsgc2008.doi, '10.1007/s10897-008-9169-9');
  assert.equal(profile.rules.find(item => item.id === 'NP-GESTATION').sourceId, 'nsgc2025');
  assert.equal(profile.rules.find(item => item.id === 'NP-OUTCOME').sourceId, 'nsgc2025');
});

test('mixed birth and relationship-history extensions remain outside the bounded notation subset', () => {
  const document = family('EXTENSIONS', ['A', 'B', 'C', 'D'].map(id => person(id)), {
    multipleBirths: [{ id: 'M', memberIds: ['A', 'B', 'C', 'D'], zygosity: 'mixed', monozygoticSubgroups: [['A', 'B']], sourceRefs: ['S'] }],
    unions: [{ id: 'U', memberIds: ['A', 'B'], certainty: 'reported', sourceRefs: ['S'], episodes: [{ id: 'E', label: '[Supplied episode]', sourceRefs: ['S'] }] }],
  });
  const result = assessPedigreeConformance(document);
  assert.equal(result.structuralValid, true);
  assert.equal(row(result, 'NP-EXTENSION', '/multipleBirths/0').state, 'unsupported');
  assert.equal(row(result, 'NP-EXTENSION', '/unions/0/episodes').state, 'unsupported');
  assert.equal(result.status, 'partial');
  assert.equal(assessPedigreeConformance(document, { profile: 'source-preserving-canonical-v1' }).status, 'conformant');
});

test('source preservation can conform while supplied woman/square conflicts with notation', () => {
  const document = single(); document.persons[0].displaySymbol = 'square';
  document.persons[0].sexAssignedAtBirth = known('male');
  const original = structuredClone(document);
  assert.equal(validatePedigree(document).valid, true);
  assert.equal(assessPedigreeConformance(document, { profile: 'source-preserving-canonical-v1' }).status, 'conformant');
  const result = assessPedigreeConformance(document);
  assert.equal(result.status, 'violation');
  const finding = row(result, 'NP-GENDER', '/persons/0/displaySymbol');
  assert.equal(finding.state, 'violation');
  assert.equal(finding.expected, 'circle');
  assert.equal(finding.observed, 'square');
  assert.equal(finding.lossAction, 'preserve-source-and-report');
  assert.deepEqual(document, original);
});

test('known identities use bounded exact terms without assigned-sex inference', () => {
  for (const [gender, symbol] of [['man', 'square'], ['boy', 'square'], ['trans man', 'square'], ['woman', 'circle'], ['girl', 'circle'], ['trans woman', 'circle'], ['nonbinary', 'diamond'], ['non-binary', 'diamond'], ['gender diverse', 'diamond']]) {
    const document = family('IDENTITY', [person('A', symbol, { gender: known(gender), sexAssignedAtBirth: known('unassigned') })]);
    assert.equal(row(assessPedigreeConformance(document), 'NP-GENDER').state, 'conformant', gender);
  }
  const document = single(); document.persons[0].gender = known('[Self-described identity]');
  assert.equal(row(assessPedigreeConformance(document), 'NP-GENDER').state, 'not-assessed');
  delete document.persons[0].gender; document.persons[0].sexAssignedAtBirth = known('female');
  assert.equal(row(assessPedigreeConformance(document), 'NP-GENDER').state, 'ambiguous');
  document.persons[0].displaySymbol = 'diamond';
  assert.equal(row(assessPedigreeConformance(document), 'NP-GENDER').state, 'conformant');
});

test('assigned-sex observations retain their separate state', () => {
  const document = family('IDENTITY', [person('A', 'diamond', { gender: known('nonbinary') })]);
  assert.equal(row(assessPedigreeConformance(document), 'NP-ASSIGNED-SEX').state, 'partial');
  document.persons[0].sexAssignedAtBirth = { status: 'unknown', sourceRefs: ['S'] };
  assert.equal(row(assessPedigreeConformance(document), 'NP-ASSIGNED-SEX').observed, 'unknown');
  document.persons[0].sexAssignedAtBirth = known('female');
  assert.equal(row(assessPedigreeConformance(document), 'NP-ASSIGNED-SEX').state, 'conformant');
  document.persons[0].sexAssignedAtBirth = known('[Supplied literal]');
  assert.equal(row(assessPedigreeConformance(document), 'NP-ASSIGNED-SEX').state, 'not-assessed');
});

test('proband focus is explicit and does not imply globally-unaffected status', () => {
  const document = conditionCase('absent'); const original = structuredClone(document);
  assert.equal(validatePedigree(document).valid, true);
  assert.equal(row(assessPedigreeConformance(document), 'NP-PROBAND').state, 'not-assessed');
  const result = assessPedigreeConformance(document, { probandConditionId: 'C' });
  assert.equal(row(result, 'NP-PROBAND').state, 'violation');
  assert.equal(row(result, 'NP-CONSULTAND').state, 'conformant');
  assert.deepEqual(document, original);
  for (const [status, expected] of [['present', 'conformant'], ['unknown', 'ambiguous'], ['uncertain', 'ambiguous'], [undefined, 'ambiguous']]) {
    assert.equal(row(assessPedigreeConformance(conditionCase(status), { probandConditionId: 'C' }), 'NP-PROBAND').state, expected);
  }
});

test('selected finding missingness remains distinct and condition-specific', () => {
  for (const status of ['present', 'absent', 'uncertain', 'unknown', undefined]) {
    const finding = row(assessPedigreeConformance(conditionCase(status)), 'NP-FINDING');
    assert.equal(finding.observed, status ?? 'not-recorded');
    assert.equal(finding.state, 'conformant');
    assert.ok(finding.reason.includes('condition-specific'));
  }
  const legacy = conditionCase('absent'); delete legacy.shadingConditions; legacy.shadingFinding = '[Condition]';
  assert.equal(row(assessPedigreeConformance(legacy), 'NP-FINDING').observed, 'absent');
});

test('carrier and manifestation remain separate observations', () => {
  const document = conditionCase('present');
  Object.assign(document.persons[0].findings[0], { carrierStatus: 'carrier', clinicalStatus: 'symptomatic' });
  const result = assessPedigreeConformance(document);
  assert.deepEqual(row(result, 'NP-CARRIER').observed, { carrierStatus: 'carrier', clinicalStatus: 'symptomatic' });
  assert.equal(row(result, 'NP-CARRIER').state, 'conformant');
  assert.equal(row(result, 'NP-GEOMETRY').state, 'not-assessed');
});

test('corrected carrier and donor requirements use explicit typed roles', () => {
  const document = family('REPRODUCTION', ['A', 'B', 'C'].map(id => person(id)), {
    parentages: [relation('G', 'A', 'C', { kind: 'gestational', gestationalRole: 'carrier' }), relation('D', 'B', 'C', { donor: true, contribution: 'oocyte' })],
  });
  assert.equal(row(assessPedigreeConformance(document), 'NP-GESTATION').state, 'conformant');
  assert.equal(row(assessPedigreeConformance(document), 'NP-DONOR').state, 'conformant');
  delete document.parentages[0].gestationalRole;
  assert.equal(row(assessPedigreeConformance(document), 'NP-GESTATION').state, 'ambiguous');
  document.parentages[1].certainty = 'uncertain';
  assert.equal(row(assessPedigreeConformance(document), 'NP-DONOR').state, 'ambiguous');
});

test('dual genetic/gestational status and unknown donor do not acquire G or D evidence', () => {
  const document = family('DUAL', [person('A'), person('C')], {
    parentages: [relation('R1', 'A', 'C'), relation('R2', 'A', 'C', { kind: 'gestational', gestationalRole: 'genetic-and-gestational' })],
  });
  assert.equal(row(assessPedigreeConformance(document), 'NP-GESTATION').expected, 'no non-genetic G assertion');
  assert.equal(row(assessPedigreeConformance(document), 'NP-DONOR').state, 'inapplicable');
});

test('outcome expectations do not claim a rendered check', () => {
  const expectations = { ongoing: 'P', 'live-birth': 'ordinary person glyph', stillbirth: 'ordinary glyph, slash and SB', 'spontaneous-loss': 'unslashed triangle', termination: 'slashed triangle', ectopic: 'slashed triangle and ECT', unknown: 'no inferred outcome glyph' };
  for (const [status, expected] of Object.entries(expectations)) {
    const document = family('OUTCOME', [person('A', 'square', { reproductiveOutcome: { status, sourceRefs: ['S'] } })]);
    const result = assessPedigreeConformance(document);
    assert.equal(row(result, 'NP-OUTCOME').expected, expected);
    assert.equal(row(result, 'NP-OUTCOME').state, 'not-assessed');
    assert.equal(row(result, 'NP-GENDER').state, ['spontaneous-loss', 'termination', 'ectopic'].includes(status) ? 'inapplicable' : 'ambiguous');
  }
});

test('project extensions are preserved and outside the notation subset', () => {
  const document = family('EXTENSIONS', [person('A'), person('B')], { parentages: [relation('SOCIAL', 'A', 'B', { kind: 'social' })] });
  const original = structuredClone(document);
  const result = assessPedigreeConformance(document);
  assert.equal(row(result, 'NP-EXTENSION').state, 'unsupported');
  assert.equal(result.status, 'partial');
  assert.equal(assessPedigreeConformance(document, { profile: 'source-preserving-canonical-v1' }).status, 'conformant');
  assert.deepEqual(document, original);
});

test('legal parent aliases remain explicit structural rejections', () => {
  const document = family('LEGAL', [person('A'), person('B')], { parentages: [relation('R', 'A', 'B', { kind: 'legal' })] });
  const result = assessPedigreeConformance(document);
  assert.equal(result.structuralValid, false);
  assert.equal(result.status, 'violation');
  assert.ok(result.validationDiagnostics.some(item => item.code === 'INVALID_ENUM'));
  assert.equal(result.results.length, 1);
});

test('invalid inputs fail before semantic observations are disclosed', () => {
  for (const input of [null, undefined, {}, [], 'pedigree-beta']) {
    const result = assessPedigreeConformance(input);
    assert.equal(result.structuralValid, false);
    assert.equal(result.status, 'violation');
    assert.equal(result.results.length, 1);
  }
});

test('every result carries stable diagnostics and excludes geometry and clinical truth', () => {
  const result = assessPedigreeConformance(single());
  assert.equal(result.profileVersion, '1.0.0');
  assert.equal(result.status, 'partial');
  assert.deepEqual(result.notAssessed, ['rendered geometry and presentation', 'clinical truth', 'complete NSGC nomenclature']);
  for (const finding of result.results) {
    for (const key of ['profileId', 'profileVersion', 'requirementId', 'source', 'path', 'expected', 'observed', 'state', 'severity', 'reason', 'lossAction']) assert.ok(Object.hasOwn(finding, key), key);
    assert.ok(finding.source.url.startsWith('https://'));
  }
  assert.equal(Object.values(result.counts).reduce((sum, count) => sum + count, 0), result.results.length);
});

test('clinical conformance requires validate-specific synchronous admission', () => {
  const document = single(); document.dataClassification = 'clinical'; document.sources[0].kind = 'supplied-record';
  assert.equal(assessPedigreeConformance(document).structuralValid, false);
  const seen = [];
  const admission = { authority: '[Host]', purpose: '[QA]', authorize: (source, context) => { seen.push(context.operation); return context.operation === 'validate'; } };
  assert.equal(assessPedigreeConformance(document, { admission }).structuralValid, true);
  assert.deepEqual(seen, ['validate']);
  assert.equal(assessPedigreeConformance(document, { admission: { ...admission, authorize: async () => true } }).structuralValid, false);
});

test('unsupported profiles, focus and options are rejected', () => {
  for (const options of [{ profile: 'nsgc-2008-only' }, { profile: null }, { probandConditionId: 'MISSING' }, { inferGender: true }, null, []]) {
    assert.throws(() => assessPedigreeConformance(single(), options), TypeError);
  }
});
