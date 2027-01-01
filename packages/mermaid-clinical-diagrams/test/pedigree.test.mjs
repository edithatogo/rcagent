import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { VALID_DOMAIN_CASES, INVALID_DOMAIN_CASES } from './domain-cases.mjs';
import {
  PEDIGREE_CONTRACT_ID,
  PEDIGREE_SCHEMA_VERSION,
  validatePedigree,
} from '../src/pedigree.mjs';

const load = (name) => JSON.parse(readFileSync(new URL(`./fixtures/${name}`, import.meta.url), 'utf8'));
const diagnosticsOf = (result) => result.diagnostics.map(({ code, path }) => ({ code, path }));
const expectations = load('expectations.json');

function rejects(document, expected) {
  const result = validatePedigree(document);
  assert.equal(result.valid, false);
  assert.deepEqual(diagnosticsOf(result), expected);
}

function freeze(value) {
  if (value !== null && typeof value === 'object') {
    for (const child of Object.values(value)) freeze(child);
    Object.freeze(value);
  }
  return value;
}

for (const { file, valid, diagnostics } of expectations) {
  test(`independent fixture: ${file}`, () => {
    const result = validatePedigree(load(file));
    assert.equal(result.valid, valid);
    assert.deepEqual(diagnosticsOf(result), diagnostics);
  });
}

test('contract metadata and schema stay within the implemented structural vocabulary', () => {
  const contract = JSON.parse(readFileSync(new URL('../contract.json', import.meta.url), 'utf8'));
  const schema = JSON.parse(readFileSync(new URL('../schema/pedigree.schema.json', import.meta.url), 'utf8'));
  assert.equal(contract.contract_id, PEDIGREE_CONTRACT_ID);
  assert.equal(contract.version, PEDIGREE_SCHEMA_VERSION);
  assert.deepEqual(schema.properties.schemaVersion.enum, ['0.1.0', '0.2.0', PEDIGREE_SCHEMA_VERSION]);
  assert.equal(schema.properties.notationProfile.const, contract.notation_profile.id);
  assert.equal(contract.capabilities.clinical_calculation, 'not_implemented');
  const supported = new Set([
    '$schema', '$id', 'title', '$comment', '$ref', '$defs', 'type', 'properties',
    'required', 'additionalProperties', 'const', 'enum', 'minLength', 'maxLength',
    'pattern', 'items', 'minItems', 'maxItems', 'uniqueItems', 'if', 'then', 'allOf', 'minimum', 'maximum',
  ]);
  function checkRule(rule) {
    if (rule === false) return;
    for (const keyword of Object.keys(rule)) assert.ok(supported.has(keyword), `Unimplemented schema keyword: ${keyword}`);
    if (rule.type === 'object') assert.equal(rule.additionalProperties, false);
    if (rule.uniqueItems) assert.deepEqual(rule.items, { $ref: '#/$defs/id' });
    if (rule.$ref) assert.ok(Object.hasOwn(schema.$defs, rule.$ref.slice('#/$defs/'.length)));
    for (const child of Object.values(rule.properties ?? {})) checkRule(child);
    for (const child of Object.values(rule.$defs ?? {})) checkRule(child);
    if (rule.items) checkRule(rule.items);
    if (rule.if) checkRule(rule.if);
    if (rule.then) checkRule(rule.then);
    for (const child of rule.allOf ?? []) checkRule(child);
  }
  checkRule(schema);
});

test('display choice does not infer or overwrite identity, findings or carrier status', () => {
  const document = load('basic.json');
  document.persons[0].gender.value = 'woman';
  document.persons[0].sexAssignedAtBirth.value = 'male';
  document.persons[0].displaySymbol = 'square';
  const before = JSON.stringify(document);
  freeze(document);
  const result = validatePedigree(document);
  assert.equal(result.valid, true);
  assert.equal(JSON.stringify(document), before);
  assert.equal(Object.hasOwn(document.persons[1], 'gender'), false);
  assert.equal(Object.hasOwn(document.persons[1], 'findings'), false);
  assert.equal(Object.hasOwn(document.persons[1], 'carrier'), false);
  assert.equal(document.persons[2].findings[0].status, 'uncertain');
  assert.ok(Object.isFrozen(result));
  assert.ok(Object.isFrozen(result.diagnostics));
});

test('union membership alone creates no parentage or inferred consanguinity', () => {
  const document = load('consanguinity.json');
  document.parentages = [];
  delete document.unions[3].consanguinity;
  freeze(document);
  assert.equal(validatePedigree(document).valid, true);
  assert.equal(document.parentages.length, 0);
  assert.equal(Object.hasOwn(document.unions[3], 'consanguinity'), false);
});

test('two unknown parent slots stay distinct and omitted parentage stays omitted', () => {
  const document = load('explicit-unknowns.json');
  document.parentages[0].parentId = null;
  document.parentages[0].certainty = 'unknown';
  assert.equal(validatePedigree(document).valid, true);
  assert.deepEqual(document.parentages.map(({ id }) => id), ['R1', 'R2']);
  document.parentages = [];
  assert.equal(validatePedigree(document).valid, true);
  assert.deepEqual(document.parentages, []);
});

test('typed references reject a source, person or union used in the wrong position', () => {
  const wrongSource = load('basic.json');
  wrongSource.persons[0].sourceRefs = ['P2'];
  rejects(wrongSource, [{ code: 'UNKNOWN_SOURCE', path: '/persons/0/sourceRefs/0' }]);
  const wrongUnion = load('basic.json');
  wrongUnion.parentages[0].unionId = 'S1';
  rejects(wrongUnion, [{ code: 'UNKNOWN_UNION', path: '/parentages/0/unionId' }]);
  const wrongMember = load('basic.json');
  wrongMember.unions[0].memberIds[0] = 'R1';
  wrongMember.parentages = [];
  rejects(wrongMember, [{ code: 'UNKNOWN_PERSON', path: '/unions/0/memberIds/0' }]);
  const wrongProband = load('basic.json');
  wrongProband.probandId = 'U1';
  rejects(wrongProband, [{ code: 'UNKNOWN_PERSON', path: '/probandId' }]);
  const wrongParent = load('multiple-unions.json');
  wrongParent.parentages[0].parentId = 'P3';
  rejects(wrongParent, [{ code: 'UNION_PARENT_MISMATCH', path: '/parentages/0/parentId' }]);
});

test('reported, unknown and not-recorded identity observations cannot silently exchange meaning', () => {
  const missingValue = load('basic.json');
  delete missingValue.persons[0].gender.value;
  rejects(missingValue, [{ code: 'REPORTED_VALUE_REQUIRED', path: '/persons/0/gender/value' }]);
  const assertedUnknown = load('basic.json');
  assertedUnknown.persons[2].gender.value = 'woman';
  rejects(assertedUnknown, [{ code: 'UNEXPECTED_OBSERVATION_VALUE', path: '/persons/2/gender/value' }]);
  const unreferencedValue = load('basic.json');
  unreferencedValue.persons[0].sexAssignedAtBirth.sourceRefs = ['S_missing'];
  rejects(unreferencedValue, [{ code: 'UNKNOWN_SOURCE', path: '/persons/0/sexAssignedAtBirth/sourceRefs/0' }]);
});

test('unknown parent identity does not acquire certainty or a union through defaults', () => {
  const claimedParent = load('explicit-unknowns.json');
  claimedParent.parentages[1].certainty = 'reported';
  rejects(claimedParent, [{ code: 'UNKNOWN_PARENT_CERTAINTY', path: '/parentages/1/certainty' }]);
  const missingIdentity = load('basic.json');
  missingIdentity.parentages[0].parentId = null;
  missingIdentity.parentages[0].certainty = 'unknown';
  rejects(missingIdentity, [{ code: 'UNKNOWN_PARENT_UNION', path: '/parentages/0/unionId' }]);
  const unknownRelationship = load('basic.json');
  unknownRelationship.parentages[0].certainty = 'unknown';
  rejects(unknownRelationship, [{ code: 'IDENTIFIED_PARENT_CERTAINTY', path: '/parentages/0/certainty' }]);
});

test('parentage checks distinguish self-parentage, repeated edges and an unsupported third parent', () => {
  const self = load('basic.json');
  self.parentages[0].childId = 'P1';
  delete self.parentages[0].unionId;
  rejects(self, [{ code: 'SELF_PARENTAGE', path: '/parentages/0' }]);
  const repeated = load('basic.json');
  repeated.parentages[1].parentId = 'P1';
  rejects(repeated, [{ code: 'DUPLICATE_PARENTAGE', path: '/parentages/1' }]);
  const third = load('multiple-unions.json');
  third.parentages.push({ id: 'R5', kind: 'genetic', parentId: 'P3', childId: 'P4', certainty: 'uncertain', sourceRefs: ['S1'] });
  rejects(third, [{ code: 'UNSUPPORTED_PARENTAGE_ARITY', path: '/parentages/4' }]);
  const childInUnion = load('basic.json');
  childInUnion.parentages[0].childId = 'P2';
  rejects(childInUnion, [{ code: 'UNION_CHILD_MEMBER', path: '/parentages/0/childId' }]);
});

test('IDs remain globally unique across people, findings and source records', () => {
  const crossKind = load('basic.json');
  crossKind.persons[2].findings[0].id = 'S1';
  rejects(crossKind, [{ code: 'DUPLICATE_ID', path: '/persons/2/findings/0/id' }]);
  const repeatedMember = load('basic.json');
  repeatedMember.unions[0].memberIds = ['P1', 'P1'];
  rejects(repeatedMember, [{ code: 'DUPLICATE_ITEM', path: '/unions/0/memberIds/1' }]);
});

test('version, types, required fields, identifiers and resource bounds fail explicitly', () => {
  rejects(null, [{ code: 'INVALID_TYPE', path: '' }]);
  rejects([], [{ code: 'INVALID_TYPE', path: '' }]);
  const version = load('basic.json');
  version.schemaVersion = '0.4.0';
  rejects(version, [{ code: 'INVALID_ENUM', path: '/schemaVersion' }]);
  const missing = load('basic.json');
  delete missing.persons;
  rejects(missing, [{ code: 'REQUIRED_FIELD', path: '/persons' }]);
  const invalidId = load('basic.json');
  invalidId.persons[0].id = 'Not an ID';
  rejects(invalidId, [{ code: 'INVALID_IDENTIFIER', path: '/persons/0/id' }]);
  const oversized = load('basic.json');
  oversized.title = 'x'.repeat(513);
  rejects(oversized, [{ code: 'INVALID_LENGTH', path: '/title' }]);
  const many = load('basic.json');
  many.persons = Array.from({ length: 201 }, (_, index) => ({ id: `P${index}`, label: '[Person A]', displaySymbol: 'diamond', sourceRefs: ['S1'] }));
  rejects(many, [{ code: 'ARRAY_SIZE', path: '/persons' }]);
});

test('legacy documents cannot silently acquire reproductive or social relationship fields', () => {
  const adoption = load('basic.json');
  adoption.parentages[0].kind = 'adoptive';
  rejects(adoption, [{ code: 'INVALID_CONSTANT', path: '/parentages/0/kind' }]);
  const gestation = load('basic.json');
  gestation.parentages[0].gestationalCarrier = true;
  rejects(gestation, [{ code: 'UNKNOWN_FIELD', path: '/parentages/0/gestationalCarrier' }]);
  const twins = load('basic.json');
  twins.persons[2].twinGroup = 'T1';
  rejects(twins, [{ code: 'UNKNOWN_FIELD', path: '/persons/2/twinGroup' }]);
});

test('diagnostics are deterministic and validation state cannot leak between pedigrees', () => {
  const invalid = load('unknown-field.json');
  const reordered = Object.fromEntries(Object.entries(invalid).reverse());
  const expected = validatePedigree(invalid);
  assert.deepEqual(validatePedigree(reordered), expected);
  assert.equal(validatePedigree(load('basic.json')).valid, true);
  assert.deepEqual(validatePedigree(invalid), expected);
  assert.equal(validatePedigree(load('consanguinity.json')).valid, true);
  assert.ok(expected.diagnostics.every(Object.isFrozen));
});

for (const example of VALID_DOMAIN_CASES) {
  test(`independent domain contract: ${example.id}`, () => {
    assert.deepEqual(validatePedigree(example.document), { valid: true, diagnostics: [] });
  });
}

for (const example of INVALID_DOMAIN_CASES) {
  test(`independent unsupported domain: ${example.id}`, () => {
    rejects(example.document, [{ code: example.path === '/reproductiveEvents' ? 'UNSUPPORTED_IN_VERSION' : 'UNKNOWN_FIELD', path: example.path }]);
  });
}

test('version 0.1 remains compatible but cannot silently acquire version 0.2 fields', () => {
  const original = load('basic.json');
  assert.equal(validatePedigree(original).valid, true);
  for (const [name, value] of [
    ['consultandId', 'P1'], ['accessibilityTitle', 'Accessible title'],
    ['description', 'Description'], ['shadingFinding', 'Condition'],
  ]) {
    const document = structuredClone(original);
    document[name] = value;
    rejects(document, [{ code: 'UNSUPPORTED_IN_VERSION', path: `/${name}` }]);
    document.schemaVersion = '0.2.0';
    assert.equal(validatePedigree(document).valid, true);
  }
  const ordered = structuredClone(original);
  ordered.persons[2].birthOrder = 1;
  rejects(ordered, [{ code: 'UNSUPPORTED_IN_VERSION', path: '/persons/2/birthOrder' }]);
  ordered.schemaVersion = '0.2.0';
  assert.equal(validatePedigree(ordered).valid, true);
});

test('birth-order ranks must be bounded integers and unique only within complete explicit sibships', () => {
  const document = structuredClone(VALID_DOMAIN_CASES.find(({ id }) => id === 'birth-order-and-distinct-roles').document);
  for (const value of [1.2, NaN, Infinity, '1', null]) {
    const invalid = structuredClone(document);
    invalid.persons[2].birthOrder = value;
    rejects(invalid, [{ code: 'INVALID_TYPE', path: '/persons/2/birthOrder' }]);
  }
  for (const value of [0, -1, 201]) {
    const invalid = structuredClone(document);
    invalid.persons[2].birthOrder = value;
    rejects(invalid, [{ code: 'NUMBER_BOUNDS', path: '/persons/2/birthOrder' }]);
  }
  document.persons[2].birthOrder = 1;
  rejects(document, [{ code: 'DUPLICATE_BIRTH_ORDER', path: '/persons/3/birthOrder' }]);
  // One identified parent and an unknown slot do not establish full siblings.
  for (const edge of document.parentages) {
    if (edge.parentId === 'B') {
      edge.parentId = null; edge.certainty = 'unknown'; delete edge.unionId;
    }
  }
  assert.equal(validatePedigree(document).valid, true);
  document.parentages = document.parentages.filter((edge) => edge.parentId !== null);
  assert.equal(validatePedigree(document).valid, true);
});

test('selected-condition shading is unambiguous without inferring unaffected status', () => {
  const document = structuredClone(VALID_DOMAIN_CASES.find(({ id }) => id === 'coincident-roles-and-independent-display').document);
  assert.equal(validatePedigree(document).valid, true);
  document.persons[0].findings.push({ id: 'F3', label: '[Condition A]', status: 'present', sourceRefs: ['S1'] });
  rejects(document, [{ code: 'AMBIGUOUS_SHADING_FINDING', path: '/persons/0/findings' }]);
  delete document.shadingFinding;
  assert.equal(validatePedigree(document).valid, true);
});

test('XML-invalid characters are rejected without rejecting valid international text', () => {
  for (const label of ['control\u0000', 'control\u000b', 'surrogate\ud800', 'noncharacter\ufffe', 'noncharacter\uffff']) {
    const document = load('basic.json');
    document.persons[0].label = label;
    rejects(document, [{ code: 'INVALID_TEXT_CHARACTER', path: '/persons/0/label' }]);
  }
  const document = load('basic.json');
  document.persons[0].label = ' Māori Ω 中文 👪\tcolumn\nline\rreturn ';
  assert.equal(validatePedigree(document).valid, true);
});
