import assert from 'node:assert/strict';
import test from 'node:test';
import { exportPedigree, importPedigree, serializePedigree } from '../src/index.mjs';
import { getPedigreeInterchangeProfile, reconstructPedigreeFromReceipt, assessGedcomParentageAssertion, PEDIGREE_INTERCHANGE_PROFILES } from '../src/interchange.mjs';
import { extendedDocument as doc, extendedPerson as person, extendedRelation as edge } from './expanded-domain-cases.mjs';

const family = () => doc('F', ['A', 'B', 'C'].map(id => person(id)), {
  parentages: [edge('AC', 'A', 'C', { role: 'paternal' }), edge('BC', 'B', 'C', { role: 'maternal' })],
});
const mapped = { sexByPerson: { A: 'male', B: 'female', C: 'other' }, allowLoss: true };
const q = { traitId: 'SYN_TRAIT', unit: '[Synthetic units]', missingValue: -9, sourceRefs: ['S'], valuesByPerson: { A: 0, B: 1.25, C: null } };
const qImport = { traitId: q.traitId, unit: q.unit, missingValue: q.missingValue };
const fam = 'plink-fam-categorical-v1'; const quant = 'plink-fam-quantitative-v1';
const pp = 'phenopackets-v2-pedigree-json-v1'; const compatible = 'phenopackets-v2-pedigree-compatible-v1';
const sourceRow = { familyId: 'F', individualId: 'A', paternalId: '0', maternalId: '0', sex: 'FEMALE', affectedStatus: 'MISSING' };

for (const profile of [fam, pp, compatible]) test(`${profile}: named profiles preserve legacy bytes and canonical sidecar`, () => {
  const document = family(); const before = serializePedigree(document);
  const named = exportPedigree(document, { ...mapped, profile });
  const old = exportPedigree(document, { ...mapped, format: profile === fam ? 'plink-fam' : 'phenopackets-v2' });
  assert.deepEqual(named.data, old.data); assert.deepEqual(named.losses, old.losses); assert.equal(named.lossless, false);
  const rebuilt = reconstructPedigreeFromReceipt(named.data, named.receipt);
  assert.deepEqual(rebuilt, document); assert.equal(serializePedigree(document), before);
  rebuilt.persons[0].label = '[Changed returned copy]'; assert.notEqual(rebuilt.persons[0].label, document.persons[0].label);
  assert.throws(() => exportPedigree(document, { profile }), error => error.diagnostics.some(d => d.code === 'FIELD_NOT_REPRESENTED'));
  const changed = structuredClone(named.receipt); changed.canonicalSource.persons[0].id = 'BROKEN';
  assert.throws(() => reconstructPedigreeFromReceipt(named.data, changed));
  assert.throws(() => reconstructPedigreeFromReceipt(profile === fam ? named.data + 'F BOGUS 0 0 0 0\n' : { persons: [] }, named.receipt), /does not match/u);
});
test('explicit profile IDs/revisions and format contradictions are enforced', () => {
  assert.equal(PEDIGREE_INTERCHANGE_PROFILES.length, 9);
  const unsupported = ['plink-ped-map-v1', 'phenopackets-v2-full-v1', 'gedcom7-full-v1', 'fhir-r5-family-history-v1', 'ga4gh-fhir-pedigree-0.1-v1'];
  for (const profile of unsupported) {
    assert.equal(getPedigreeInterchangeProfile(profile).state, 'unsupported');
    assert.throws(() => exportPedigree(family(), { profile, allowLoss: true }), /Unsupported profile/u);
  }
  for (const options of [{ profile: 'unknown' }, { profile: fam, revision: 2 }, { profile: fam, format: 'phenopackets-v2' }, { profile: fam, quantitative: q }, { profile: fam, allowLoss: 'true' }]) assert.throws(() => exportPedigree(family(), options));
  for (const profile of [undefined, null, 1, false, {}, []]) {
    assert.throws(() => exportPedigree(family(), { profile, allowLoss: true }), /Profile must be a string/u);
    assert.throws(() => importPedigree('', { profile, dataClassification: 'synthetic' }), /Profile must be a string/u);
  }
  const nonplain = Object.assign(Object.create({ inherited: true }), { profile: fam });
  assert.throws(() => exportPedigree(family(), nonplain), /plain object/u);
  assert.throws(() => importPedigree('', nonplain), /plain object/u);
  assert.throws(() => reconstructPedigreeFromReceipt('', { schemaVersion: 'unknown' }), /receipt version/u);
  const copied = getPedigreeInterchangeProfile(fam); copied.state = 'changed'; assert.equal(getPedigreeInterchangeProfile(fam).state, 'supported');
});
test('strict Phenopackets enums differ from PLINK and preserve compatibility profile', () => {
  const source = { persons: [{ ...sourceRow, sex: 1, affectedStatus: 0 }] };
  assert.throws(() => importPedigree(source, { profile: pp, dataClassification: 'synthetic' }), /enum strings/u);
  for (const options of [{ profile: compatible }, { format: 'phenopackets-v2' }]) {
    const result = importPedigree(source, { ...options, dataClassification: 'synthetic' });
    assert.equal(result.mappings.sexByPerson.P1, 'female'); assert.equal(result.document.persons[0].gender, undefined);
  }
  const strict = importPedigree(JSON.stringify({ persons: [sourceRow] }), { profile: pp, dataClassification: 'synthetic' });
  assert.equal(strict.mappings.sexByPerson.P1, 'female');
  const plink = importPedigree('F A 0 0 1 0\n', { profile: fam, dataClassification: 'synthetic' }); assert.equal(plink.mappings.sexByPerson.P1, 'male');
  assert.throws(() => importPedigree('{', { profile: pp, dataClassification: 'synthetic' }), /JSON is invalid/u);
});
test('quantitative FAM preserves zero, decimals, missing policy and source through sidecar', () => {
  const document = family(); const result = exportPedigree(document, { ...mapped, profile: quant, quantitative: q });
  assert.deepEqual(result.data.trim().split('\n').map(line => line.split('\t')[5]), ['0', '1.25', '-9']);
  assert.ok(result.losses.some(d => d.code === 'QUANTITATIVE_METADATA_SIDECAR'));
  assert.deepEqual(reconstructPedigreeFromReceipt(result.data, result.receipt), document);
  assert.throws(() => exportPedigree(document, { profile: quant, quantitative: q }), error => error.diagnostics.some(d => d.code === 'QUANTITATIVE_METADATA_SIDECAR'));
  const imported = importPedigree(result.data, { profile: quant, quantitative: qImport, dataClassification: 'synthetic' });
  assert.deepEqual(imported.quantitative.valuesByPerson, { P1: 0, P2: 1.25, P3: null });
  assert.equal(imported.document.conditions, undefined); assert.ok(imported.document.persons.every(p => p.findings === undefined));
  const returned = exportPedigree(imported.document, { ...imported.mappings, profile: quant, quantitative: imported.quantitative, allowLoss: true });
  assert.equal(returned.data, result.data);
  const alternate = importPedigree('F A 0 0 0 -9\n', { profile: quant, quantitative: { ...qImport, missingValue: -99 }, dataClassification: 'synthetic' });
  assert.equal(alternate.quantitative.valuesByPerson.P1, -9, 'Declared missing policy matters; -9 can be observed under another sentinel.');
});
test('quantitative missingness, invalid numbers and metadata omissions fail explicitly', () => {
  for (const changed of [{}, { ...q, unit: '' }, { ...q, missingValue: 0 }, { ...q, missingValue: NaN }, { ...q, valuesByPerson: { A: 0 } },
    { ...q, valuesByPerson: { ...q.valuesByPerson, A: Infinity } }, { ...q, valuesByPerson: { ...q.valuesByPerson, A: -9 } },
    { ...q, sourceRefs: ['MISSING'] }, { ...q, extra: true }]) assert.throws(() => exportPedigree(family(), { ...mapped, profile: quant, quantitative: changed }));
  assert.throws(() => exportPedigree(family(), { ...mapped, profile: quant, quantitative: q, findingLabel: 'K' }), /separate/u);
  for (const token of ['NaN', 'Infinity', '0x10', '1e999', 'word']) assert.throws(() => importPedigree(`F A 0 0 0 ${token}\n`, { profile: quant, quantitative: qImport, dataClassification: 'synthetic' }), /finite decimal/u);
});
const genealogy = () => ({ profile: 'gedcom7-relationship-assertions-v1', dataClassification: 'synthetic', familyId: '@F1@', childId: '@C1@',
  familyRolePointers: { HUSB: '@A1@', WIFE: '@B1@' }, pedigree: 'BIRTH', sourceRefs: ['[Original synthetic GEDCOM assertion]'] });
test('GEDCOM BIRTH/HUSB/WIFE preserve ambiguity and create no genetic/sex claims', () => {
  const input = genealogy(); const before = structuredClone(input); const result = assessGedcomParentageAssertion(input);
  assert.equal(result.state, 'ambiguous'); assert.deepEqual(result.geneticEdges, []); assert.deepEqual(result.inferredSex, []);
  assert.deepEqual(input, before); result.source.familyRolePointers.HUSB = 'different'; assert.deepEqual(input, before);
  const canonical = family(); canonical.parentages = [];
  assert.equal(canonical.parentages.length, 0, 'The assertion reviewer never mutates a canonical source.');
  for (const pedigree of ['ADOPTED', 'FOSTER', 'SEALING', 'OTHER']) assert.equal(assessGedcomParentageAssertion({ ...input, pedigree }).state, 'unsupported');
  for (const changed of [{ ...input, dataClassification: 'clinical' }, { ...input, pedigree: 'GENETIC' }, { ...input, sourceRefs: [] }, { ...input, familyRolePointers: { FATHER: 'X' } }, { ...input, rawFile: 'not admitted' }]) assert.throws(() => assessGedcomParentageAssertion(changed));
});
test('profile APIs retain per-operation clinical admission and no hidden policy sidecar', () => {
  const source = family(); source.dataClassification = 'clinical'; source.sources[0].kind = 'supplied-record';
  assert.throws(() => exportPedigree(source, { profile: fam, allowLoss: true }), /Invalid canonical/u);
  const calls = []; const admission = { authority: '[Synthetic authority]', purpose: '[Test]', authorize: (_, c) => { calls.push(c.operation); return c.operation === 'export'; } };
  const result = exportPedigree(source, { profile: fam, allowLoss: true, admission });
  assert.deepEqual(calls, ['export']); assert.equal(result.receipt.mappings.admission, undefined);
  assert.throws(() => reconstructPedigreeFromReceipt(result.data, result.receipt, { admission }), /Invalid canonical/u);
  assert.deepEqual(calls, ['export', 'import']);
});
test('independent review: PLINK missing sentinel is a negative safe integer', () => {
  for (const missingValue of [-9.5, -9007199254740992]) {
    assert.throws(() => exportPedigree(family(), { ...mapped, profile: quant, quantitative: { ...q, missingValue } }), /integer/u);
    assert.throws(() => importPedigree('F A 0 0 0 0\n', { profile: quant, dataClassification: 'synthetic', quantitative: { ...qImport, missingValue } }), /integer/u);
  }
});
test('independent safety review: quantitative references and reconstruction receipts are bounded', () => {
  for (const sourceRefs of [['S', 'S'], Array(201).fill('S')]) assert.throws(() => exportPedigree(family(), { ...mapped, profile: quant, quantitative: { ...q, sourceRefs } }), /unique declared/u);
  const result = exportPedigree(family(), { ...mapped, profile: pp }); result.receipt.padding = 'x'.repeat(4_194_304);
  assert.throws(() => reconstructPedigreeFromReceipt(result.data, result.receipt), /4,194,304/u);
  assert.throws(() => assessGedcomParentageAssertion({ ...genealogy(), sourceRefs: Array(65).fill('S') }), /source references/u);
});
test('independent review: JSON object order is immaterial but arrays and values matter', () => {
  const original = family(); const result = exportPedigree(original, { ...mapped, profile: pp });
  const reorder = value => Array.isArray(value) ? value.map(reorder) : value !== null && typeof value === 'object'
    ? Object.fromEntries(Object.entries(value).reverse().map(([k, v]) => [k, reorder(v)])) : value;
  assert.deepEqual(reconstructPedigreeFromReceipt(reorder(result.data), reorder(result.receipt)), original);
  const reversed = structuredClone(result.data); reversed.persons.reverse();
  assert.throws(() => reconstructPedigreeFromReceipt(reversed, result.receipt), /does not match/u);
  const changed = structuredClone(result.data); changed.persons[0].sex = 'FEMALE';
  assert.throws(() => reconstructPedigreeFromReceipt(changed, result.receipt), /does not match/u);
});
for (const contribution of ['mitochondrial', 'embryo']) for (const profile of [fam, pp]) for (const explicit of [false, true]) {
  test(`independent review: ${profile} abstains for ${contribution} contribution with ${explicit ? 'explicit' : 'source'} slots`, () => {
    const document = family(); document.parentages[1].contribution = contribution;
    const options = { ...mapped, profile, ...(explicit ? { parentSlots: { C: { paternal: 'A', maternal: 'B' } } } : {}) };
    const before = structuredClone(document);
    assert.throws(() => exportPedigree(document, options), e => e.diagnostics?.some(d => d.code === 'UNSUPPORTED_GENETIC_CONTRIBUTION'));
    assert.deepEqual(document, before);
  });
}
