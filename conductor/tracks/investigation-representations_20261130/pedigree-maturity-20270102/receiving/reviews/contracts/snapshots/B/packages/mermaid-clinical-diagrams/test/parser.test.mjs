import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import {
  parsePedigree, PedigreeSyntaxError,
  PEDIGREE_MAX_SOURCE_LENGTH, PEDIGREE_MAX_LINES, PEDIGREE_MAX_LINE_LENGTH,
} from '../src/parser.mjs';

const basic = readFileSync(new URL('./fixtures/production-basic.mmd', import.meta.url), 'utf8');
const minimal = 'pedigree-beta\ndata synthetic\nsource S "Original synthetic source"\nperson P "[Person A]" symbol=diamond source=S\n';

function syntax(source, pattern) {
  assert.throws(() => parsePedigree(source), (error) => {
    assert.ok(error instanceof PedigreeSyntaxError);
    assert.equal(error.code, 'PEDIGREE_SYNTAX');
    assert.match(error.message, pattern);
    assert.ok(error.line > 0 && error.column > 0);
    assert.deepEqual(error.diagnostics, []);
    return true;
  });
}

function domain(source, code, path) {
  assert.throws(() => parsePedigree(source), (error) => {
    assert.ok(error instanceof PedigreeSyntaxError);
    assert.equal(error.code, 'PEDIGREE_DOMAIN');
    assert.ok(error.diagnostics.some((entry) => entry.code === code && entry.path === path), JSON.stringify(error.diagnostics));
    return true;
  });
}

test('all production declarations map to explicit canonical records', () => {
  const document = parsePedigree(basic);
  assert.equal(document.schemaVersion, '0.3.0');
  assert.equal(document.id, 'FAMILY_DEMO');
  assert.equal(document.notationProfile, 'nsgc-pedigree-2008-2022-2025corr');
  assert.equal(document.dataClassification, 'synthetic');
  assert.equal(document.title, 'Synthetic pedigree');
  assert.equal(document.accessibilityTitle, 'Two-generation synthetic family');
  assert.equal(document.description, 'Original synthetic example with explicitly reported genetic relationships.');
  assert.deepEqual(document.sources, [
    { id: 'S1', label: 'Synthetic family report', kind: 'synthetic-fixture' },
    { id: 'S2', label: 'Synthetic assessment', kind: 'synthetic-fixture' },
  ]);
  assert.deepEqual(document.persons.map(({ id, displaySymbol, birthOrder }) => ({ id, displaySymbol, birthOrder })), [
    { id: 'A', displaySymbol: 'square', birthOrder: undefined },
    { id: 'B', displaySymbol: 'circle', birthOrder: undefined },
    { id: 'C', displaySymbol: 'diamond', birthOrder: 1 },
    { id: 'D', displaySymbol: 'circle', birthOrder: 2 },
  ]);
  assert.deepEqual(document.persons[0].gender, { status: 'reported', value: 'man', sourceRefs: ['S1'] });
  assert.deepEqual(document.persons[0].sexAssignedAtBirth, { status: 'reported', value: 'male', sourceRefs: ['S1'] });
  assert.deepEqual(document.persons[2].sourceRefs, ['S1', 'S2']);
  assert.deepEqual(document.persons[2].gender, { status: 'unknown', sourceRefs: ['S1'] });
  assert.deepEqual(document.persons[2].sexAssignedAtBirth, { status: 'not-recorded', sourceRefs: ['S1'] });
  assert.deepEqual(document.persons[2].findings, [{ id: 'FC', label: 'Condition A', status: 'present', sourceRefs: ['S2'] }]);
  assert.deepEqual(document.unions[0], {
    id: 'U', memberIds: ['A', 'B'], certainty: 'reported', sourceRefs: ['S1'],
    consanguinity: { status: 'absent', sourceRefs: ['S1'] },
  });
  assert.deepEqual(document.parentages.map(({ parentId, childId, unionId }) => [parentId, childId, unionId]), [
    ['A', 'C', 'U'], ['B', 'C', 'U'], ['A', 'D', 'U'], ['B', 'D', 'U'],
  ]);
  assert.equal(document.probandId, 'C');
  assert.equal(document.consultandId, 'D');
  assert.equal(document.shadingFinding, 'Condition A');
});

test('references and observations may precede their declarations without inference', () => {
  const document = parsePedigree(`pedigree-beta
data synthetic
finding F P "Condition A" status=absent source=S
gender P reported "woman" source=S
sexAssignedAtBirth P reported "male" source=S
union U P Q certainty=uncertain source=S
person Q "[Person B]" symbol=circle source=S
source S "Synthetic source"
person P "[Person A]" symbol=square source=S
`);
  const person = document.persons.find(({ id }) => id === 'P');
  assert.equal(person.displaySymbol, 'square');
  assert.equal(person.gender.value, 'woman');
  assert.equal(person.sexAssignedAtBirth.value, 'male');
  assert.equal(person.findings[0].status, 'absent');
  assert.deepEqual(document.parentages, []);
  assert.equal(Object.hasOwn(document.unions[0], 'consanguinity'), false);
  assert.equal(Object.hasOwn(document.persons[0], 'gender'), false);
});

test('explicit unknown parent slots remain separate and no union is manufactured', () => {
  const document = parsePedigree(`${minimal}parent R1 ? -> P certainty=unknown source=S
parent R2 ? -> P certainty=unknown source=S
`);
  assert.deepEqual(document.parentages.map(({ id, parentId, certainty }) => [id, parentId, certainty]), [
    ['R1', null, 'unknown'], ['R2', null, 'unknown'],
  ]);
  assert.deepEqual(document.unions, []);
  assert.equal(document.persons.length, 1);
});

test('comments, Unicode, quoted punctuation and JSON escapes preserve supplied text', () => {
  const text = '原始 👪 — "quoted" \\ literal %%{ text\nnext\tcolumn < & >';
  const document = parsePedigree(`%% Heading comment\r\n${minimal.replace('"[Person A]"', JSON.stringify(text))}%% trailing comment\n`);
  assert.equal(document.persons[0].label, text);
  assert.equal(parsePedigree(minimal.replace('source=S', 'source = S %% note')).persons[0].sourceRefs[0], 'S');
});

test('metadata aliases and distinct roles are explicit; a person may hold both roles', () => {
  const document = parsePedigree(`${minimal}title: "Title"\naccTitle "Accessible"\naccDescr "Description"\nproband P\nconsultand P\n`);
  assert.equal(document.title, 'Title');
  assert.equal(document.accessibilityTitle, 'Accessible');
  assert.equal(document.description, 'Description');
  assert.equal(document.probandId, document.consultandId);
});

test('each parse returns fresh independent state, including after a failed parse', () => {
  const first = parsePedigree(basic);
  first.persons[0].label = 'changed';
  assert.throws(() => parsePedigree(`${minimal}twins X P Q`));
  const second = parsePedigree(minimal);
  assert.equal(second.persons.length, 1);
  assert.equal(Object.hasOwn(second, 'probandId'), false);
  assert.equal(Object.hasOwn(second, 'shadingFinding'), false);
  assert.equal(parsePedigree(basic).persons[0].label, '[Person A]');
});

for (const [name, source, pattern] of [
  ['empty', '', /header/],
  ['comment only', '%% nothing\n', /header/],
  ['wrong header', 'flowchart TD\n', /header/],
  ['header suffix', 'pedigree-beta extra\n', /arguments/],
  ['missing declaration', minimal.replace('data synthetic\n', ''), /data synthetic/],
  ['unsupported data declaration', minimal.replace('data synthetic', 'data public'), /synthetic or clinical/],
  ['duplicate declaration', `${minimal}data synthetic\n`, /Duplicate data/],
  ['duplicate header', `${minimal}pedigree-beta\n`, /Unsupported declaration/],
  ['unsupported twins', `${minimal}twins T P Q\n`, /Unsupported declaration twins/],
  ['unsupported adoption', `${minimal}adopt R P Q\n`, /Unsupported declaration adopt/],
  ['unsupported reproductive attribute', minimal.replace('source=S', 'source=S gestationalCarrier=true'), /Unsupported attribute gestationalCarrier/],
  ['duplicate attribute', minimal.replace('source=S', 'source=S symbol=circle'), /Duplicate attribute symbol/],
  ['missing symbol', minimal.replace('symbol=diamond ', ''), /Required attribute symbol/],
  ['missing source', minimal.replace(' source=S', ''), /Required attribute source/],
  ['missing assignment', minimal.replace('symbol=diamond', 'symbol diamond'), /Expected '='/],
  ['missing attribute value', minimal.replace('source=S', 'source='), /Expected a value/],
  ['quoted vocabulary', minimal.replace('symbol=diamond', 'symbol="diamond"'), /unquoted vocabulary/],
  ['multiple single values', minimal.replace('symbol=diamond', 'symbol=diamond,circle'), /takes one value/],
  ['trailing comma', minimal.replace('source=S', 'source=S,'), /Expected a value/],
  ['unquoted label', minimal.replace('"[Person A]"', 'Person'), /JSON-quoted person label/],
  ['unclosed string', minimal.replace('"[Person A]"', '"[Person A]'), /Unterminated/],
  ['bad JSON escape', minimal.replace('"[Person A]"', '"\\q"'), /valid JSON/],
  ['invalid token', minimal.replace('symbol=diamond', 'symbol=@'), /Unexpected character/],
  ['missing person identifier', `${minimal}proband\n`, /arguments/],
  ['missing source identifier', `${minimal}source "S" "source"\n`, /source identifier/],
  ['unknown observation person', `${minimal}gender Q unknown source=S\n`, /undeclared person Q/],
  ['duplicate observation', `${minimal}gender P unknown source=S\ngender P unknown source=S\n`, /Duplicate gender/],
  ['duplicate metadata', `${minimal}title "A"\ntitle "B"\n`, /Duplicate title/],
  ['unquoted metadata', `${minimal}title Plain\n`, /JSON-quoted text/],
  ['invalid birth-order literal', minimal.replace('source=S', 'source=S birthOrder=oldest'), /positive integer/],
  ['invalid arrow', `${minimal}parent R P P certainty=reported source=S\n`, /Expected '->'/],
  ['directive', `${minimal}%%{init: {}}%%\n`, /Configuration directives/],
  ['source too long', 'x'.repeat(PEDIGREE_MAX_SOURCE_LENGTH + 1), /Source exceeds/],
  ['too many lines', '\n'.repeat(PEDIGREE_MAX_LINES), /lines/],
  ['line too long', '%%' + 'x'.repeat(PEDIGREE_MAX_LINE_LENGTH), /Line exceeds/],
]) {
  test(`syntax rejection: ${name}`, () => syntax(source, pattern));
}

test('input types are checked before textual processing', () => {
  for (const value of [null, {}, [], 1, true, undefined]) assert.throws(() => parsePedigree(value), TypeError);
});

test('syntax locations report the failing source line and token column', () => {
  assert.throws(() => parsePedigree(`${minimal}  title Plain\n`), (error) => {
    assert.equal(error.line, 5);
    assert.equal(error.column, 9);
    return true;
  });
});

for (const [name, source, code, path] of [
  ['clinical declaration without host admission', minimal.replace('data synthetic', 'data clinical'), 'CLINICAL_ADMISSION_REQUIRED', '/dataClassification'],
  ['unknown source', minimal.replace('source=S', 'source=MISSING'), 'UNKNOWN_SOURCE', '/persons/0/sourceRefs/0'],
  ['duplicate entity', `${minimal}source S "Duplicate"\n`, 'DUPLICATE_ID', '/sources/1/id'],
  ['unknown symbol', minimal.replace('symbol=diamond', 'symbol=hexagon'), 'INVALID_ENUM', '/persons/0/displaySymbol'],
  ['unknown consultand', `${minimal}consultand Q\n`, 'UNKNOWN_PERSON', '/consultandId'],
  ['unknown proband', `${minimal}proband Q\n`, 'UNKNOWN_PERSON', '/probandId'],
  ['unsupported life state', minimal.replace('source=S', 'source=S life=normal'), 'INVALID_ENUM', '/persons/0/lifeStatus'],
  ['unknown union member', `${minimal}union U P Q certainty=reported source=S\n`, 'UNKNOWN_PERSON', '/unions/0/memberIds/1'],
  ['unknown union', `${minimal}person Q "Q" symbol=circle source=S\nparent R P -> Q certainty=reported source=S union=MISSING\n`, 'UNKNOWN_UNION', '/parentages/0/unionId'],
  ['self parentage', `${minimal}parent R P -> P certainty=reported source=S\n`, 'SELF_PARENTAGE', '/parentages/0'],
  ['unknown parent certainty', `${minimal}parent R ? -> P certainty=reported source=S\n`, 'UNKNOWN_PARENT_CERTAINTY', '/parentages/0/certainty'],
  ['unreported value', `${minimal}gender P unknown "woman" source=S\n`, 'UNEXPECTED_OBSERVATION_VALUE', '/persons/0/gender/value'],
  ['missing reported value', `${minimal}gender P reported source=S\n`, 'REPORTED_VALUE_REQUIRED', '/persons/0/gender/value'],
  ['empty title', `${minimal}title ""\n`, 'INVALID_LENGTH', '/title'],
  ['zero birth order', minimal.replace('source=S', 'source=S birthOrder=0'), 'NUMBER_BOUNDS', '/persons/0/birthOrder'],
  ['large birth order', minimal.replace('source=S', 'source=S birthOrder=201'), 'NUMBER_BOUNDS', '/persons/0/birthOrder'],
  ['unsafe integer birth order', minimal.replace('source=S', 'source=S birthOrder=9007199254740992'), 'INVALID_TYPE', '/persons/0/birthOrder'],
  ['invalid XML character', minimal.replace('"[Person A]"', '"\\u0000"'), 'INVALID_TEXT_CHARACTER', '/persons/0/label'],
  ['ambiguous selected finding', `${minimal}shade "Condition"\nfinding F1 P "Condition" status=present source=S\nfinding F2 P "Condition" status=unknown source=S\n`, 'AMBIGUOUS_SHADING_FINDING', '/persons/0/findings'],
]) {
  test(`semantic rejection: ${name}`, () => domain(source, code, path));
}

test('directed ancestry cycles fail while consanguinity remains an explicit observation', () => {
  const people = `${minimal}person Q "[Person B]" symbol=circle source=S\nperson C "[Person C]" symbol=diamond source=S\n`;
  domain(`${people}parent R1 P -> Q certainty=reported source=S\nparent R2 Q -> C certainty=reported source=S\nparent R3 C -> P certainty=reported source=S\n`, 'DIRECTED_PARENTAGE_CYCLE', '/parentages');
  const document = parsePedigree(`${people}union U P Q certainty=reported source=S consanguinity=present\nparent R1 P -> C certainty=reported source=S union=U\nparent R2 Q -> C certainty=reported source=S union=U\n`);
  assert.equal(document.unions[0].consanguinity.status, 'present');
  assert.equal(document.parentages.length, 2);
});

test('multiple unions and half siblings preserve explicit memberships', () => {
  const document = parsePedigree(`${minimal}
person Q "[Person B]" symbol=circle source=S
person R "[Person C]" symbol=circle source=S
person X "[Child A]" symbol=diamond source=S birthOrder=1
person Y "[Child B]" symbol=diamond source=S birthOrder=1
union U P Q certainty=reported source=S
union V P R certainty=reported source=S
parent PX P -> X certainty=reported source=S union=U
parent QX Q -> X certainty=reported source=S union=U
parent PY P -> Y certainty=reported source=S union=V
parent RY R -> Y certainty=reported source=S union=V
`);
  assert.deepEqual(document.unions.map(({ memberIds }) => memberIds), [['P', 'Q'], ['P', 'R']]);
  assert.deepEqual(document.parentages.map(({ childId, unionId }) => [childId, unionId]), [['X', 'U'], ['X', 'U'], ['Y', 'V'], ['Y', 'V']]);
  assert.deepEqual(document.persons.slice(-2).map(({ birthOrder }) => birthOrder), [1, 1]);
});
