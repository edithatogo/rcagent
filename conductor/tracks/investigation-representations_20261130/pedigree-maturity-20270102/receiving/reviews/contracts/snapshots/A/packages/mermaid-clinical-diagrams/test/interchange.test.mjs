import assert from 'node:assert/strict';
import test from 'node:test';
import {
  validatePedigree, serializePedigree, deserializePedigree, exportPedigree, importPedigree, PedigreeInterchangeError,
} from '../src/index.mjs';
import { EXPANDED_DOMAIN_CASES, extendedDocument, extendedPerson, extendedRelation } from './expanded-domain-cases.mjs';

// Independent format oracle:
// https://www.cog-genomics.org/plink/1.9/formats#fam
// https://phenopacket-schema.readthedocs.io/en/latest/pedigree.html
// Phenopackets JSON emits enum names; its internal FEMALE=1 / MALE=2 ordinals
// deliberately differ from PLINK's male=1 / female=2 convention.
const classified = { dataClassification: 'synthetic' };
const optionsFor = format => ({ format, allowLoss: true, conditionId: 'K' });
function family() {
  return extendedDocument('FAMILY', [
    extendedPerson('P1', 'circle', { gender: { status: 'reported', value: '[Supplied gender A]', sourceRefs: ['S'] },
      findings: [{ id: 'F1', label: '[Condition K]', conditionId: 'K', status: 'absent', sourceRefs: ['S'] },
        { id: 'F1B', label: '[Condition J]', conditionId: 'J', status: 'present', sourceRefs: ['S'] }] }),
    extendedPerson('P2', 'square', { findings: [{ id: 'F2', label: '[Condition K]', conditionId: 'K', status: 'uncertain', sourceRefs: ['S'] }] }),
    extendedPerson('CHILD', 'diamond', { findings: [{ id: 'FC', label: '[Condition K]', conditionId: 'K', status: 'present', sourceRefs: ['S'] }] }),
  ], {
    conditions: [{ id: 'K', label: '[Condition K]', sourceRefs: ['S'] }, { id: 'J', label: '[Condition J]', sourceRefs: ['S'] }],
    shadingConditions: ['J', 'K'],
    parentages: [
      extendedRelation('PATERNAL', 'P1', 'CHILD', { role: 'paternal' }),
      extendedRelation('MATERNAL', 'P2', 'CHILD', { role: 'maternal' }),
    ],
  });
}
const rows = text => text.trim().split('\n').map(line => line.split(/\s+/u));
const reduced = (document, more = {}) => exportPedigree(document, { ...optionsFor('plink-fam'), ...more });
const personRow = (individualId, sex = 'UNKNOWN_SEX', affectedStatus = 'MISSING', extra = {}) => ({
  familyId: 'F', individualId, paternalId: '0', maternalId: '0', sex, affectedStatus, ...extra,
});
const jsonComponent = persons => ({ persons });

for (const fixture of EXPANDED_DOMAIN_CASES) test('canonical JSON round trip retains every expanded source field: ' + fixture.id, () => {
  const before = JSON.stringify(fixture.document);
  const encoded = serializePedigree(fixture.document);
  assert.ok(encoded.endsWith('\n'));
  assert.deepEqual(deserializePedigree(encoded), fixture.document);
  assert.equal(JSON.stringify(fixture.document), before);
});

test('canonical serialization enforces the same UTF-8 byte limit as its decoder', () => {
  const large = size => extendedDocument('UNICODE', Array.from({ length: size }, (_, i) => extendedPerson('P' + i, 'diamond', {
    label: '中'.repeat(512),
    findings: Array.from({ length: 4 }, (_, j) => ({ id: 'F' + i + '_' + j, label: '文'.repeat(512), status: 'unknown', sourceRefs: ['S'] })),
  })));
  const document = large(80);
  const encoded = serializePedigree(document);
  assert.ok(Buffer.byteLength(encoded, 'utf8') <= 1_048_576);
  assert.deepEqual(deserializePedigree(encoded), document);
  const tooLarge = large(160);
  assert.equal(validatePedigree(tooLarge).valid, true, 'The source model is valid; the file-byte contract is the distinct boundary.');
  assert.ok(JSON.stringify(tooLarge).length < 1_048_576);
  assert.ok(Buffer.byteLength(JSON.stringify(tooLarge), 'utf8') > 1_048_576);
  assert.throws(() => serializePedigree(tooLarge), /byte interchange limit/u);
});

test('canonical interchange rejects malformed, oversized and structurally invalid input', () => {
  for (const bad of ['{', '', 'null', '[]', '{}', '42']) assert.throws(() => deserializePedigree(bad), PedigreeInterchangeError);
  assert.throws(() => deserializePedigree(7), /UTF-8 text/u);
  assert.throws(() => deserializePedigree(' '.repeat(1_048_577)), /UTF-8 text/u);
  assert.throws(() => serializePedigree({}), PedigreeInterchangeError);
});

test('PLINK export uses explicit role and sex mappings and exactly one phenotype', () => {
  const document = family();
  const before = JSON.stringify(document);
  const result = reduced(document, { sexByPerson: { P1: 'male', P2: 'female', CHILD: 'other' } });
  assert.deepEqual(rows(result.data), [
    ['FAMILY', 'P1', '0', '0', '1', '1'],
    ['FAMILY', 'P2', '0', '0', '2', '0'],
    ['FAMILY', 'CHILD', 'P1', 'P2', '0', '2'],
  ]);
  assert.equal(result.lossless, false);
  assert.equal(result.mediaType, 'text/plain');
  assert.ok(result.losses.some(item => item.code === 'COARSENED_SEX' && item.path === '/persons/2'));
  assert.ok(result.losses.some(item => item.code === 'COARSENED_FINDING' && item.path === '/persons/1/findings/0/status'));
  assert.ok(result.losses.some(item => item.path === '/persons/0/findings/1/status' && item.code === 'FIELD_NOT_REPRESENTED'));
  assert.equal(JSON.stringify(document), before);
});

test('display shape, supplied gender and source order never choose sex or genetic parent slots', () => {
  const document = family();
  for (const relation of document.parentages) delete relation.role;
  document.persons[0].sexAssignedAtBirth = { status: 'reported', value: 'male', sourceRefs: ['S'] };
  const result = reduced(document);
  assert.deepEqual(rows(result.data).map(row => row.slice(2, 5)), [['0', '0', '0'], ['0', '0', '0'], ['0', '0', '0']]);
  assert.equal(result.losses.filter(item => item.code === 'UNMAPPED_EXTERNAL_SEX').length, 3);
  assert.ok(result.losses.some(item => item.path === '/parentages/0/parentId'));
  const explicit = reduced(document, { parentSlots: { CHILD: { paternal: 'P2', maternal: 'P1' } } });
  assert.deepEqual(rows(explicit.data)[2].slice(2, 4), ['P2', 'P1']);
  const deliberatelyOmitted = reduced(family(), { parentSlots: { CHILD: { paternal: null } } });
  assert.deepEqual(rows(deliberatelyOmitted.data)[2].slice(2, 4), ['0', 'P2']);
});

function exportedParentSlots(result, childId = 'CHILD') {
  if (result.format === 'plink-fam') {
    const child = rows(result.data).find(row => row[1] === childId);
    assert.ok(child, 'The child must remain represented in the export.');
    return child.slice(2, 4);
  }
  const child = result.data.persons.find(person => person.individualId === childId);
  assert.ok(child, 'The child must remain represented in the export.');
  return [child.paternalId, child.maternalId];
}

function expectRoleConflict(document, format, slots, sourcePath) {
  const sourcePaths = Array.isArray(sourcePath) ? sourcePath : [sourcePath];
  assert.throws(() => exportPedigree(document, {
    ...optionsFor(format), parentSlots: { CHILD: slots },
  }), error => {
    assert.ok(error instanceof PedigreeInterchangeError);
    assert.ok(error.diagnostics.some(item => item.code === 'CONFLICTING_PARENT_ROLE' && sourcePaths.includes(item.path)),
      'The rejection must identify the supplied role that the mapping contradicts.');
    return true;
  }, 'allowLoss cannot authorise contradicting a supplied parental role.');
}

for (const format of ['plink-fam', 'phenopackets-v2']) {
  for (const [role, opposite, parentId, expectedSlots] of [
    ['paternal', 'maternal', 'P1', ['P1', '0']],
    ['maternal', 'paternal', 'P2', ['0', 'P2']],
  ]) test(`${format}: a mapped ${role} record cannot be reassigned to the ${opposite} slot`, () => {
    const document = family();
    document.parentages = document.parentages.filter(relation => relation.role === role);
    assert.equal(validatePedigree(document).valid, true);
    const before = JSON.stringify(document);
    const consistent = exportPedigree(document, {
      ...optionsFor(format), parentSlots: { CHILD: { [role]: parentId, [opposite]: null } },
    });
    assert.deepEqual(exportedParentSlots(consistent), expectedSlots);
    assert.equal(consistent.losses.some(loss => loss.path === '/parentages/0/role'), false,
      'An unchanged supplied role is represented by its matching external slot.');
    expectRoleConflict(document, format, { [role]: null, [opposite]: parentId }, '/parentages/0/role');
    assert.equal(JSON.stringify(document), before, 'Mappings cannot rewrite the source relation.');
  });

  test(`${format}: explicit parent-pair mappings preserve reported roles and reject pair reversal`, () => {
    const document = family();
    assert.equal(validatePedigree(document).valid, true);
    const before = JSON.stringify(document);
    const consistent = exportPedigree(document, {
      ...optionsFor(format), parentSlots: { CHILD: { paternal: 'P1', maternal: 'P2' } },
    });
    assert.deepEqual(exportedParentSlots(consistent), ['P1', 'P2']);
    assert.equal(consistent.losses.some(loss => /^\/parentages\/\d+\/role$/u.test(loss.path)), false);
    expectRoleConflict(document, format, { paternal: 'P2', maternal: 'P1' }, ['/parentages/0/role', '/parentages/1/role']);
    assert.equal(JSON.stringify(document), before);
  });

  test(`${format}: an explicitly unspecified source role remains a reported loss after caller mapping`, () => {
    const document = family();
    for (const relation of document.parentages) relation.role = 'unspecified';
    assert.equal(validatePedigree(document).valid, true);
    const before = JSON.stringify(document);
    const result = exportPedigree(document, {
      ...optionsFor(format), parentSlots: { CHILD: { paternal: 'P2', maternal: 'P1' } },
    });
    assert.deepEqual(exportedParentSlots(result), ['P2', 'P1']);
    for (const index of [0, 1]) assert.ok(result.losses.some(loss =>
      loss.code === 'FIELD_NOT_REPRESENTED' && loss.path === `/parentages/${index}/role`),
    'Caller mapping does not preserve the source assertion that a role was unspecified.');
    assert.equal(JSON.stringify(document), before);
  });

  test(`${format}: remapped external IDs report each displaced canonical identity and reference`, () => {
    const document = family(); const before = JSON.stringify(document);
    const unchanged = exportPedigree(document, {
      ...optionsFor(format), externalIds: { P1: 'P1', P2: 'P2', CHILD: 'CHILD' },
    });
    assert.deepEqual(exportedParentSlots(unchanged), ['P1', 'P2']);
    const mappedOptions = { ...optionsFor(format), externalIds: { P1: 'EXTERNAL_PARENT', CHILD: 'EXTERNAL_CHILD' } };
    const result = exportPedigree(document, mappedOptions);
    assert.deepEqual(exportedParentSlots(result, 'EXTERNAL_CHILD'), ['EXTERNAL_PARENT', 'P2']);
    const displacedPaths = [
      '/persons/0/id', '/persons/2/id', '/parentages/0/parentId',
      '/parentages/0/childId', '/parentages/1/childId',
    ];
    for (const path of displacedPaths) {
      assert.ok(result.losses.some(loss => loss.code === 'FIELD_NOT_REPRESENTED' && loss.path === path), path);
      assert.equal(unchanged.losses.some(loss => loss.path === path), false, path);
    }
    for (const path of ['/persons/1/id', '/parentages/1/parentId']) {
      assert.equal(result.losses.some(loss => loss.path === path), false, 'Unchanged identities remain represented: ' + path);
    }
    assert.throws(() => exportPedigree(document, { ...mappedOptions, allowLoss: false }), error => {
      assert.ok(error instanceof PedigreeInterchangeError);
      assert.deepEqual(error.diagnostics, result.losses);
      return true;
    });
    assert.equal(JSON.stringify(document), before);
  });
}

test('reduced exports require explicit loss acknowledgement with field-level diagnostics', () => {
  const document = family();
  for (const format of ['plink-fam', 'phenopackets-v2']) {
    let refused;
    try { exportPedigree(document, { format, conditionId: 'K' }); }
    catch (error) { refused = error; }
    assert.ok(refused instanceof PedigreeInterchangeError);
    assert.match(refused.message, /allowLoss/u);
    const expectedPaths = ['/title', '/sources/0/label', '/persons/0/label', '/persons/0/gender/value', '/shadingConditions/0', '/parentages/0/id'];
    for (const path of expectedPaths) assert.ok(refused.diagnostics.some(item => item.path === path), path);
    const admitted = exportPedigree(document, optionsFor(format));
    assert.deepEqual(admitted.losses, refused.diagnostics);
    assert.ok(admitted.losses.every(item => typeof item.code === 'string' && item.path.startsWith('/') && item.message.length > 0));
  }
});

for (const format of ['plink-fam', 'phenopackets-v2']) {
  test(`${format}: explicitly empty canonical collections retain their exact loss paths`, () => {
    const document = extendedDocument('EMPTY_COLLECTIONS', [extendedPerson('P', 'diamond', {
      findings: [], molecularResults: [],
    })], {
      conditions: [], multipleBirths: [], reproductiveEvents: [], parentageHypotheses: [],
    });
    const absent = extendedDocument('EMPTY_COLLECTIONS', [extendedPerson('P')]);
    const before = JSON.stringify(document);
    const options = { format, sexByPerson: { P: 'unknown' } };
    assert.deepEqual(validatePedigree(document), { valid: true, diagnostics: [] });
    const result = exportPedigree(document, { ...options, allowLoss: true });
    const absentResult = exportPedigree(absent, { ...options, allowLoss: true });
    const optionalPaths = [
      '/persons/0/findings', '/persons/0/molecularResults', '/conditions',
      '/multipleBirths', '/reproductiveEvents', '/parentageHypotheses',
    ];
    for (const path of optionalPaths) assert.equal(absentResult.losses.some(loss =>
      loss.path === path || loss.path.startsWith(path + '/')), false,
    'An omitted optional collection must not acquire an invented loss: ' + path);
    assert.throws(() => exportPedigree(document, options), error => {
      assert.ok(error instanceof PedigreeInterchangeError);
      assert.deepEqual(error.diagnostics, result.losses,
        'Default refusal and explicit acknowledgement must describe the same source losses.');
      return true;
    });
    const expectedPaths = ['/unions', '/parentages', ...optionalPaths].sort();
    assert.deepEqual(result.losses.filter(loss => expectedPaths.includes(loss.path))
      .map(loss => ({ code: loss.code, path: loss.path })).sort((a, b) => a.path.localeCompare(b.path, 'en')),
    expectedPaths.map(path => ({ code: 'FIELD_NOT_REPRESENTED', path })),
    'An explicitly supplied empty collection remains a source field absent from either reduced format.');
    assert.equal(JSON.stringify(document), before);
  });

  test(`${format}: an empty nested episode collection is a loss distinct from an omitted collection`, () => {
    const document = extendedDocument('EMPTY_EPISODES', ['P1', 'P2'].map(id => extendedPerson(id)), {
      unions: [{ id: 'U', memberIds: ['P1', 'P2'], certainty: 'reported', sourceRefs: ['S'], episodes: [] }],
    });
    const absent = structuredClone(document);
    delete absent.unions[0].episodes;
    const options = { format, sexByPerson: { P1: 'unknown', P2: 'unknown' } };
    assert.deepEqual(validatePedigree(document), { valid: true, diagnostics: [] });
    const result = exportPedigree(document, { ...options, allowLoss: true });
    const absentResult = exportPedigree(absent, { ...options, allowLoss: true });
    const path = '/unions/0/episodes';
    assert.equal(absentResult.losses.some(loss => loss.path === path || loss.path.startsWith(path + '/')), false);
    assert.throws(() => exportPedigree(document, options), error => {
      assert.ok(error instanceof PedigreeInterchangeError);
      assert.deepEqual(error.diagnostics, result.losses);
      return true;
    });
    assert.deepEqual(result.losses.filter(loss => loss.path === path)
      .map(loss => ({ code: loss.code, path: loss.path })), [{ code: 'FIELD_NOT_REPRESENTED', path }]);
    assert.deepEqual(result.losses.filter(loss => loss.path !== path), absentResult.losses,
      'Supplying an empty episode collection changes precisely its own loss entry.');
  });
}

test('Phenopackets emits enum strings and retains its distinct enum semantics', () => {
  const result = exportPedigree(family(), {
    ...optionsFor('phenopackets-v2'), sexByPerson: { P1: 'male', P2: 'female', CHILD: 'other' },
  });
  assert.deepEqual(result.data.persons.map(person => person.sex), ['MALE', 'FEMALE', 'OTHER_SEX']);
  assert.deepEqual(result.data.persons.map(person => person.affectedStatus), ['UNAFFECTED', 'MISSING', 'AFFECTED']);
  assert.equal(result.mediaType, 'application/json');
  const names = ['MALE', 'FEMALE', 'OTHER_SEX', 'UNKNOWN_SEX'];
  const symbolic = importPedigree(jsonComponent(names.map((sex, i) => personRow('P' + i, sex))), { format: 'phenopackets-v2', ...classified });
  assert.deepEqual(Object.values(symbolic.mappings.sexByPerson), ['male', 'female', 'other', 'unknown']);
  const numeric = importPedigree(jsonComponent([personRow('MALE', 2, 2), personRow('FEMALE', 1, 1), personRow('OTHER', 3, 0), personRow('UNKNOWN', 0, 0)]),
    { format: 'phenopackets-v2', ...classified });
  assert.deepEqual(Object.values(numeric.mappings.sexByPerson), ['male', 'female', 'other', 'unknown']);
  assert.deepEqual(numeric.document.persons.map(person => person.findings[0].status), ['present', 'absent', 'unknown', 'unknown']);
  const plink = importPedigree('F MALE 0 0 1 2\nF FEMALE 0 0 2 1\n', { format: 'plink-fam', ...classified });
  assert.deepEqual(Object.values(plink.mappings.sexByPerson), ['male', 'female']);
});

test('the importer preserves external identity in mappings without inferring display sex', () => {
  const original = 'F M 0 0 1 1\nF F 0 0 2 1\nF C M F 0 2\n';
  const result = importPedigree(original, { format: 'plink-fam', ...classified });
  assert.deepEqual(result.document.persons.map(person => person.id), ['P1', 'P2', 'P3']);
  assert.deepEqual(result.document.persons.map(person => person.displaySymbol), ['diamond', 'diamond', 'diamond']);
  assert.ok(result.document.persons.every(person => !Object.hasOwn(person, 'gender') && !Object.hasOwn(person, 'sexAssignedAtBirth')));
  assert.deepEqual(result.mappings.externalIds, { P1: 'M', P2: 'F', P3: 'C' });
  assert.deepEqual(result.document.parentages.map(edge => [edge.parentId, edge.childId, edge.role]), [['P1', 'P3', 'paternal'], ['P2', 'P3', 'maternal']]);
  const replay = exportPedigree(result.document, { format: 'plink-fam', allowLoss: true, ...result.mappings });
  assert.deepEqual(rows(replay.data), rows(original));
  assert.equal(result.lossless, false, 'Canonical display/provenance fields are not promised by the reduced format.');
});

test('parent sentinel 0 remains unrepresented rather than creating unknown-parent individuals', () => {
  const result = importPedigree('F CHILD 0 0 0 -9\n', { format: 'plink-fam', ...classified });
  assert.equal(result.document.persons.length, 1);
  assert.equal(result.document.parentages.length, 0);
  assert.equal(result.document.persons[0].findings[0].status, 'unknown');
  assert.deepEqual(result.mappings.parentSlots.P1, { paternal: null, maternal: null });
  assert.equal(result.losses.filter(item => item.code === 'PARENT_NOT_REPRESENTED').length, 2);
  assert.equal(result.losses.some(item => item.code === 'SOURCE_ID_MAPPING'), true);
});

test('family-plus-person identity isolates repeated external identifiers in separate families', () => {
  const input = 'F1 A 0 0 1 1\nF1 B A 0 0 2\nF2 A 0 0 2 0\nF2 B 0 A 0 0\n';
  const result = importPedigree(input, { format: 'plink-fam', ...classified });
  assert.equal(result.document.persons.length, 4);
  assert.deepEqual(result.document.parentages.map(edge => [edge.parentId, edge.childId]), [['P1', 'P2'], ['P3', 'P4']]);
  assert.deepEqual(rows(exportPedigree(result.document, { format: 'plink-fam', allowLoss: true, ...result.mappings }).data), rows(input));
});

test('uncertain, hypothesis, adoptive and unspecified genetic records are never reduced into established parental slots', () => {
  const document = family();
  document.parentages[0].certainty = 'uncertain';
  document.parentages[1].kind = 'adoptive';
  delete document.parentages[1].role;
  assert.deepEqual(rows(reduced(document).data)[2].slice(2, 4), ['0', '0']);
  const hypothetical = family();
  hypothetical.parentageHypotheses = [{ id: 'H', label: '[Candidate relation]', sourceRefs: ['S'] }];
  hypothetical.parentages[0].hypothesisId = 'H';
  assert.deepEqual(rows(reduced(hypothetical).data)[2].slice(2, 4), ['0', 'P2']);
  assert.throws(() => reduced(document, { parentSlots: { CHILD: { paternal: 'P1' } } }), /reported genetic/u);
});

test('legacy label-based phenotype selection remains explicit and mutually exclusive with condition IDs', () => {
  const document = family();
  const result = exportPedigree(document, { format: 'plink-fam', allowLoss: true, findingLabel: '[Condition J]' });
  assert.deepEqual(rows(result.data).map(row => row[5]), ['2', '0', '0']);
  assert.throws(() => reduced(document, { findingLabel: '[Condition J]' }), /conditionId or findingLabel/u);
  const ambiguous = family();
  ambiguous.persons[0].findings.push({ id: 'DUPLICATE_LABEL', label: '[Condition K]', status: 'present', sourceRefs: ['S'] });
  assert.throws(() => exportPedigree(ambiguous, { format: 'plink-fam', allowLoss: true, findingLabel: '[Condition K]' }), /Multiple source findings/u);
});

for (const [name, extra, pattern] of [
  ['unknown format', { format: 'ped' }, /format/u],
  ['unknown option', { unsupported: true }, /Unsupported export option/u],
  ['nonboolean loss acknowledgement', { allowLoss: 'true' }, /boolean/u],
  ['unknown condition', { conditionId: 'MISSING' }, /declared condition/u],
  ['empty finding label', { conditionId: undefined, findingLabel: '' }, /nonempty/u],
  ['sex mapping unknown person', { sexByPerson: { MISSING: 'male' } }, /undeclared person/u],
  ['invalid sex mapping', { sexByPerson: { P1: 'invalid' } }, /sex must be/u],
  ['invalid slot name', { parentSlots: { CHILD: { left: 'P1' } } }, /paternal or maternal/u],
  ['invalid slot value', { parentSlots: { CHILD: { paternal: 9 } } }, /IDs/u],
  ['unrelated slot identity', { parentSlots: { P1: { paternal: 'P2' } } }, /reported genetic/u],
  ['same parent twice', { parentSlots: { CHILD: { paternal: 'P1', maternal: 'P1' } } }, /different people/u],
  ['cross-family parent', { familyIds: { P1: 'OTHER_FAMILY' } }, /cross family/u],
  ['reserved person zero', { externalIds: { P1: '0' } }, /reserved/u],
  ['duplicate external identity', { externalIds: { P1: 'SAME', P2: 'SAME' } }, /unique/u],
  ['whitespace FAM identity', { externalIds: { P1: 'two words' } }, /Invalid individual ID/u],
  ['oversized external identity', { externalIds: { P1: 'A'.repeat(257) } }, /Invalid individual ID/u],
  ['control-character family identity', { familyId: 'F\t1' }, /Invalid family ID/u],
  ['array mapping', { externalIds: [] }, /object/u],
]) test('reduced export rejects ' + name, () => {
  assert.throws(() => reduced(family(), extra), pattern);
});

test('ambiguous reported genetic roles require an explicit eligible source mapping', () => {
  const document = family();
  document.persons.push(extendedPerson('P3'));
  document.parentages.push(extendedRelation('OTHER_PATERNAL', 'P3', 'CHILD', { role: 'paternal', contribution: 'mitochondrial' }));
  assert.throws(() => reduced(document), /Ambiguous parental slot/u);
  const result = reduced(document, { parentSlots: { CHILD: { paternal: 'P1' } } });
  assert.equal(rows(result.data)[2][2], 'P1');
  assert.ok(result.losses.some(item => item.path === '/parentages/2/parentId'));
});

for (const [name, input, pattern] of [
  ['empty input', '', /1 to 200/u],
  ['genotype-bearing PED', 'F P 0 0 1 2 A G\n', /exactly six fields/u],
  ['truncated row', 'F P 0 0 1\n', /six fields/u],
  ['unsupported sex', 'F P 0 0 9 2\n', /sex code/u],
  ['quantitative phenotype', 'F P 0 0 1 3.75\n', /quantitative/u],
  ['unknown phenotype code', 'F P 0 0 1 -1\n', /categorical/u],
  ['reserved individual zero', 'F 0 0 0 0 0\n', /reserved/u],
  ['duplicate identity', 'F P 0 0 0 0\nF P 0 0 0 0\n', /Duplicate/u],
  ['missing parent', 'F P UNKNOWN 0 0 0\n', /parent reference/u],
  ['parent in other family', 'F1 A 0 0 0 0\nF2 B A 0 0 0\n', /same family/u],
]) test('FAM import rejects ' + name, () => {
  assert.throws(() => importPedigree(input, { format: 'plink-fam', ...classified }), pattern);
});

test('reduced import rejects malformed options, invalid pedigree objects and unknown enum values', () => {
  const good = jsonComponent([personRow('P')]);
  assert.throws(() => importPedigree(good, { format: 'unknown', ...classified }), /format/u);
  assert.throws(() => importPedigree(good, { format: 'phenopackets-v2' }), /classification/u);
  assert.throws(() => importPedigree(good, { format: 'phenopackets-v2', ...classified, unexpected: true }), /Unsupported import option/u);
  assert.throws(() => importPedigree(good, null), /object/u);
  for (const value of [null, 7, [], Object.create({ persons: [] })]) assert.throws(() => importPedigree(value, { format: 'phenopackets-v2', ...classified }), PedigreeInterchangeError);
  for (const value of [{ pedigree: good }, { persons: null }, { persons: [null] }, { persons: [{ individualId: 'P' }] },
    { persons: [{ ...personRow('P'), extra: 'field' }] },
    { persons: [personRow('P', 'INVALID')] }, { persons: [personRow('P', 99)] },
    { persons: [personRow('P', 'UNKNOWN_SEX', 'INVALID')] }, { persons: [personRow('P', 'UNKNOWN_SEX', 99)] }]) {
    assert.throws(() => importPedigree(value, { format: 'phenopackets-v2', ...classified }), PedigreeInterchangeError);
  }
  assert.throws(() => importPedigree('{', { format: 'phenopackets-v2', ...classified }), /JSON is invalid/u);
  for (const format of ['plink-fam', 'phenopackets-v2']) assert.throws(() => importPedigree(' '.repeat(1_048_577), { format, ...classified }), PedigreeInterchangeError);
  assert.throws(() => importPedigree(Array.from({ length: 201 }, (_, index) => 'F P' + index + ' 0 0 0 0').join('\n'), { format: 'plink-fam', ...classified }), /1 to 200/u);
});

test('Phenopackets import does not admit hidden non-enumerable identity fields', () => {
  const hidden = Object.defineProperties({}, Object.fromEntries(
    Object.entries(personRow('P')).map(([key, value]) => [key, { value }]),
  ));
  assert.throws(() => importPedigree(jsonComponent([hidden]), { format: 'phenopackets-v2', ...classified }),
    { name: 'PedigreeInterchangeError', message: 'Invalid familyId for phenopackets-v2' });
});

test('Phenopackets JSON input with spaced family identifiers retains valid component mappings', () => {
  const input = jsonComponent([personRow('Person A', 'FEMALE', 'UNAFFECTED', { familyId: 'Family A' })]);
  const imported = importPedigree(JSON.stringify(input), { format: 'phenopackets-v2', ...classified, sourceLabel: '[Synthetic component]', conditionLabel: '[Supplied finding]' });
  assert.equal(imported.document.sources[0].label, '[Synthetic component]');
  assert.equal(imported.document.conditions[0].label, '[Supplied finding]');
  const result = exportPedigree(imported.document, { format: 'phenopackets-v2', allowLoss: true, ...imported.mappings });
  assert.deepEqual(result.data, input);
});

test('unimplemented family-history formats cannot acquire clinical semantics through the reduced adapters', () => {
  // Original synthetic snippets: no genetic or sex assertions are inferred.
  const gedcom = '0 HEAD\n1 GEDC\n2 VERS 7.0\n0 @A@ INDI\n0 @B@ INDI\n0 @C@ INDI\n1 FAMC @F@\n2 PEDI BIRTH\n0 @F@ FAM\n1 HUSB @A@\n1 WIFE @B@\n1 CHIL @C@\n0 TRLR\n';
  const familyHistory = { resourceType: 'FamilyMemberHistory', status: 'completed', patient: { reference: 'Patient/SYNTHETIC' }, relationship: { text: '[Supplied relationship]' } };
  for (const [format, input] of [['gedcom7', gedcom], ['gedcomx', { persons: [] }], ['fhir-r5-familymemberhistory', familyHistory], ['plink-ped-map', 'F P 0 0 1 2 A G\n']]) {
    const before = structuredClone(input);
    assert.throws(() => importPedigree(input, { format, ...classified }), /Import format must be/u);
    assert.throws(() => exportPedigree(family(), { format, allowLoss: true }), /Export format must be/u);
    assert.deepEqual(input, before);
  }
  const completePhenopacket = { id: 'SYNTHETIC', subject: { id: 'P' }, pedigree: jsonComponent([personRow('P')]) };
  assert.throws(() => importPedigree(completePhenopacket, { format: 'phenopackets-v2', ...classified }), /not an entire Phenopacket/u);
});
