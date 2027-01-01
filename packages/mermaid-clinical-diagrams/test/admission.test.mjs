import assert from 'node:assert/strict';
import test from 'node:test';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { createMermaid } from 'mermaid';
import { streamWriter } from '@mermaid-js/core/svg';
import { JSDOM } from 'jsdom';
import {
  validatePedigree, parsePedigree, layoutPedigree, renderPedigree,
  pedigreeDiagram, createPedigreeDiagram, registerClinicalDiagrams,
  assertStandalonePedigreeSource, renderStandalonePedigree,
  serializePedigree, deserializePedigree, exportPedigree, importPedigree,
} from '../src/index.mjs';
import { writePedigree } from '../src/renderer.mjs';
import { checkPedigreeAdmission } from '../src/admission.mjs';
import { extendedDocument, extendedPerson } from './expanded-domain-cases.mjs';

// These are original synthetic placeholders labelled clinical only to exercise
// the code boundary. They contain no patient information and confer no authority.
const clinical = () => ({
  ...extendedDocument('ADMISSION_FIXTURE', [extendedPerson('P')]),
  dataClassification: 'clinical',
  sources: [{ id: 'S', kind: 'supplied-record', label: '[Synthetic admission-test record]' }],
});
const clinicalSource = [
  'pedigree-beta', 'data clinical', 'id ADMISSION_FIXTURE',
  'title "[Synthetic admission-test record]"',
  'source S "[Synthetic admission-test record]"',
  'person P "[Person P]" symbol=diamond source=S',
].join('\n');
const fam = 'F P 0 0 0 0\n';
const policy = authorize => ({ authority: '[Synthetic test host authority]', purpose: '[Synthetic boundary test]', authorize });
const allowed = () => policy(() => true);
const hasCode = (error, code) => error?.diagnostics?.some(item => item.code === code) === true;
const assertDenied = fn => assert.throws(fn, error => hasCode(error, 'CLINICAL_ADMISSION_REQUIRED'));
const nativeContext = { idPrefix: 'admission', rootId: 'admission', version: '13.0.0', config: { theme: 'default' } };
function svgSource(svg) {
  const dom = new JSDOM(svg, { contentType: 'image/svg+xml' });
  try { return JSON.parse(dom.window.document.querySelector('.pedigree-source-metadata').textContent).source; }
  finally { dom.window.close(); }
}

test('clinical validation is denied by default and does not relabel the record', () => {
  const document = clinical(); const before = JSON.stringify(document);
  const result = validatePedigree(document);
  assert.equal(result.valid, false);
  assert.ok(result.diagnostics.some(item => item.code === 'CLINICAL_ADMISSION_REQUIRED'));
  assert.equal(JSON.stringify(document), before);
});

for (const [name, invoke] of [
  ['text parse', () => parsePedigree(clinicalSource)],
  ['layout', () => layoutPedigree(clinical())],
  ['direct SVG render', () => renderPedigree(clinical())],
  ['standalone source', () => assertStandalonePedigreeSource(clinicalSource)],
  ['canonical JSON serialisation', () => serializePedigree(clinical())],
  ['canonical JSON deserialisation', () => deserializePedigree(JSON.stringify(clinical()))],
  ['reduced export', () => exportPedigree(clinical(), { format: 'plink-fam', allowLoss: true })],
  ['reduced import', () => importPedigree(fam, { format: 'plink-fam', dataClassification: 'clinical' })],
  ['native plugin layout', () => pedigreeDiagram.layout(clinical())],
  ['native writer', () => writePedigree(clinical(), {}, nativeContext, streamWriter())],
  ['native plugin renderer', () => pedigreeDiagram.render(clinical(), {}, nativeContext, streamWriter())],
]) test('default denial covers ' + name, () => { assertDenied(invoke); });

test('default native parser yields a failed parse model for a clinical declaration', () => {
  const result = pedigreeDiagram.parse(clinicalSource);
  assert.equal(result.model, null);
  assert.equal(result.diagnostics[0].severity, 'error');
  assert.match(result.diagnostics[0].message, /CLINICAL_ADMISSION_REQUIRED/u);
});

for (const [name, invoke] of [
  ['direct SVG render', (document, layout, admission) => renderPedigree(document, { admission })],
  ['native writer', (document, layout, admission, writer) => writePedigree(document, layout, { ...nativeContext, pedigreeAdmission: admission }, writer)],
  ['native plugin renderer', (document, layout, admission, writer) => createPedigreeDiagram({ admission }).render(document, layout, nativeContext, writer)],
]) test('invalid clinical model never reaches the admission policy: ' + name, () => {
  const document = clinical();
  document.persons[0].displaySymbol = 'triangle';
  const before = JSON.stringify(document);
  const layout = layoutPedigree(extendedDocument('ADMISSION_FIXTURE', [extendedPerson('P')]));
  const visited = [];
  const admission = policy((snapshot, context) => { visited.push({ snapshot, context }); return true; });
  const writer = streamWriter();
  assert.throws(() => invoke(document, layout, admission, writer), error =>
    error?.diagnostics?.some(item => item.path === '/persons/0/displaySymbol') === true,
  'The malformed source must be rejected by model validation.');
  assert.deepEqual(visited, [], 'An admission decision only receives a structurally valid source.');
  assert.equal(writer.finish(), '', 'No partial SVG may be emitted for the malformed model.');
  assert.equal(JSON.stringify(document), before);
});

test('standalone denies clinical source before touching the host instance', async () => {
  const calls = [];
  const host = { initialize() { calls.push('initialize'); } };
  await assert.rejects(() => renderStandalonePedigree(host, 'blocked', clinicalSource), error => hasCode(error, 'CLINICAL_ADMISSION_REQUIRED'));
  assert.deepEqual(calls, []);
});

for (const [name, make] of [
  ['false', () => false], ['undefined', () => undefined], ['number', () => 1],
  ['string', () => 'true'], ['object', () => ({ approved: true })],
  ['resolved Promise', () => Promise.resolve(true)],
  ['rejected Promise', () => Promise.reject(new Error('Synthetic policy rejection'))],
  ['thrown error', () => { throw new Error('Synthetic policy failure'); }],
]) test('host admission requires literal synchronous true: ' + name, () => {
  const result = validatePedigree(clinical(), { admission: policy(make) });
  assert.equal(result.valid, false);
  assert.ok(result.diagnostics.some(item => item.code === 'CLINICAL_ADMISSION_DENIED'));
});

for (const [name, change] of [
  ['authority missing', value => { delete value.authority; }],
  ['authority empty', value => { value.authority = ' '; }],
  ['purpose missing', value => { delete value.purpose; }],
  ['purpose empty', value => { value.purpose = ''; }],
  ['authority too long', value => { value.authority = 'A'.repeat(513); }],
  ['purpose control character', value => { value.purpose = 'test\npurpose'; }],
  ['callback missing', value => { delete value.authorize; }],
  ['callback not a function', value => { value.authorize = true; }],
]) test('host policy rejects incomplete identity: ' + name, () => {
  const admission = allowed(); change(admission);
  const result = validatePedigree(clinical(), { admission });
  assert.equal(result.valid, false);
  assert.ok(result.diagnostics.some(item => item.code === 'CLINICAL_ADMISSION_REQUIRED'));
});

test('the authorisation callback receives a deeply frozen source copy and frozen operation context', () => {
  const document = clinical(); const before = JSON.stringify(document); let visited = false;
  const admission = policy((copy, context) => {
    visited = true;
    assert.notStrictEqual(copy, document);
    assert.deepEqual(copy, document);
    for (const value of [copy, copy.persons, copy.persons[0], copy.persons[0].sourceRefs, context]) assert.equal(Object.isFrozen(value), true);
    assert.throws(() => { copy.persons[0].label = '[Changed]'; }, TypeError);
    assert.throws(() => { context.operation = 'export'; }, TypeError);
    assert.equal(context.operation, 'validate');
    assert.equal(context.authority, admission.authority);
    assert.equal(context.purpose, admission.purpose);
    return true;
  });
  assert.deepEqual(validatePedigree(document, { admission }), { valid: true, diagnostics: [] });
  assert.equal(visited, true);
  assert.equal(JSON.stringify(document), before);
});

test('a policy limited to parsing cannot authorise rendering or export', () => {
  const admission = policy((document, context) => document.dataClassification === 'clinical' && context.operation === 'parse');
  const document = parsePedigree(clinicalSource, { admission });
  assert.equal(document.dataClassification, 'clinical');
  assert.throws(() => layoutPedigree(document, { admission }), error => hasCode(error, 'CLINICAL_ADMISSION_DENIED'));
  assert.throws(() => renderPedigree(document, { admission }), error => hasCode(error, 'CLINICAL_ADMISSION_DENIED'));
  assert.throws(() => exportPedigree(document, { format: 'plink-fam', allowLoss: true, admission }), error => hasCode(error, 'CLINICAL_ADMISSION_DENIED'));
});

test('admitted direct APIs preserve clinical classification and report actual operations', () => {
  const seen = [];
  const admission = policy((document, context) => { seen.push(context.operation); return document.dataClassification === 'clinical'; });
  const document = parsePedigree(clinicalSource, { admission });
  assert.equal(document.sources[0].kind, 'supplied-record');
  assert.deepEqual(validatePedigree(document, { admission }), { valid: true, diagnostics: [] });
  const layout = layoutPedigree(document, { admission });
  assert.ok(layout.header.some(line => line.includes('Clinical pedigree')));
  const svg = renderPedigree(document, { admission });
  assert.deepEqual(svgSource(svg), document);
  assert.equal(svg.includes('Synthetic supplied pedigree'), false);
  assert.deepEqual(deserializePedigree(serializePedigree(document, { admission }), { admission }), document);
  const reduced = exportPedigree(document, { format: 'plink-fam', allowLoss: true, admission });
  const imported = importPedigree(reduced.data, { format: 'plink-fam', dataClassification: 'clinical', admission });
  assert.equal(imported.document.dataClassification, 'clinical');
  assert.equal(imported.document.sources[0].kind, 'supplied-record');
  assert.deepEqual([...new Set(seen)].sort(), ['deserialize', 'export', 'import', 'layout', 'parse', 'render', 'serialize', 'validate']);
});

test('actual native Mermaid and standalone rendering require the registered and caller admission policy', async () => {
  const admission = allowed();
  const host = createMermaid();
  await registerClinicalDiagrams(host, { admission });
  const rendered = await renderStandalonePedigree(host, 'admitted', clinicalSource, 'dark', { admission });
  assert.deepEqual(svgSource(rendered.svg), rendered.document);
  assert.equal(rendered.document.dataClassification, 'clinical');
  assert.deepEqual(rendered.warnings, []);
  const instance = createPedigreeDiagram({ admission });
  const parsed = instance.parse(clinicalSource);
  assert.equal(parsed.model.dataClassification, 'clinical');
  const writer = streamWriter();
  instance.render(parsed.model, instance.layout(parsed.model), nativeContext, writer);
  assert.equal(svgSource(writer.finish()).dataClassification, 'clinical');
  await assert.rejects(() => renderStandalonePedigree(host, 'caller-not-admitted', clinicalSource), error => hasCode(error, 'CLINICAL_ADMISSION_REQUIRED'));
  const defaultHost = createMermaid();
  await registerClinicalDiagrams(defaultHost);
  await assert.rejects(() => renderStandalonePedigree(defaultHost, 'host-not-admitted', clinicalSource, 'default', { admission }));
});

test('synthetic fixtures do not acquire clinical classification or require a policy', () => {
  const document = extendedDocument('SYNTHETIC', [extendedPerson('A')]);
  let called = false;
  const admission = policy(() => { called = true; throw new Error('Must not run'); });
  assert.deepEqual(validatePedigree(document, { admission }), { valid: true, diagnostics: [] });
  assert.equal(called, false);
  assert.equal(deserializePedigree(serializePedigree(document)).dataClassification, 'synthetic');
});

test('unsupported operations and oversized admission snapshots fail before callback execution', () => {
  let called = false;
  const admission = policy(() => { called = true; return true; });
  assert.equal(checkPedigreeAdmission(clinical(), admission, 'unknown')[0].code, 'INVALID_ADMISSION_OPERATION');
  assert.equal(checkPedigreeAdmission({ dataClassification: 'other' }, admission, 'validate')[0].code, 'UNSUPPORTED_DATA_CLASSIFICATION');
  assert.equal(checkPedigreeAdmission({ dataClassification: 'clinical', suppliedText: 'X'.repeat(1_048_577) }, admission)[0].code, 'CLINICAL_ADMISSION_BOUNDS');
  assert.equal(called, false);
});

test('the supplied CLI never admits a clinical declaration and leaves no output', async () => {
  const folder = await mkdtemp(join(tmpdir(), 'pedigree-admission-'));
  try {
    const input = join(folder, 'synthetic-admission-case.mmd');
    const output = join(folder, 'not-created.svg');
    await writeFile(input, clinicalSource);
    const result = spawnSync(process.execPath, [new URL('../scripts/render.mjs', import.meta.url).pathname, input, output], { encoding: 'utf8', timeout: 20000 });
    assert.equal(result.status, 1);
    assert.match(result.stderr, /CLINICAL_ADMISSION_REQUIRED/u);
    await assert.rejects(() => readFile(output), { code: 'ENOENT' });
  } finally { await rm(folder, { recursive: true, force: true }); }
});
