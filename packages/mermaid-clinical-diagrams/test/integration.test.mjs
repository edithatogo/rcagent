import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile, mkdtemp, writeFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { JSDOM } from 'jsdom';
import { createMermaid, readManifest } from 'mermaid';
import {
  parsePedigree, pedigreeDiagram, registerClinicalDiagrams,
  renderStandalonePedigree, assertStandalonePedigreeSource, assertStandaloneSvg,
} from '../src/index.mjs';

const source = await readFile(new URL('./fixtures/production-basic.mmd', import.meta.url), 'utf8');
const xml = svg => new JSDOM(svg, { contentType: 'image/svg+xml' }).window.document;
const metadata = svg => JSON.parse(xml(svg).querySelector('desc.pedigree-source-metadata').textContent).source;
async function instance() {
  const mermaid = createMermaid();
  await registerClinicalDiagrams(mermaid);
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', theme: 'default' });
  return mermaid;
}

test('package manifest and public registration use the actual pinned native v13 contract', async () => {
  const pkg = JSON.parse(await readFile(new URL('../package.json', import.meta.url), 'utf8'));
  const runtime = JSON.parse(await readFile(new URL('../node_modules/mermaid/package.json', import.meta.url), 'utf8'));
  assert.equal(runtime.version, '13.0.0');
  assert.equal(pkg.peerDependencies.mermaid, runtime.version);
  assert.equal(pkg.peerDependencies['@mermaid-js/core'], '13.0.0');
  assert.equal(readManifest(pkg.mermaid).id, 'rcagent-pedigree');
  assert.equal(pedigreeDiagram.kind, 'diagram');
  assert.equal(pedigreeDiagram.layoutKind, 'custom');
  assert.equal(pedigreeDiagram.detector(' \npedigree-beta\n'), true);
  assert.equal(pedigreeDiagram.detector('pedigree-betax\n'), false);
  const mermaid = await instance();
  assert.equal(mermaid.detectType(source), 'rcagent-pedigree');
  assert.equal(mermaid.supportsFormat('rcagent-pedigree', 'svg'), true);
  assert.equal(mermaid.supportsFormat('rcagent-pedigree', 'ascii'), false);
  assert.equal((await mermaid.parse('flowchart TD\nA-->B')).diagramType, 'flowchart-v2');
  const manifestHost = createMermaid();
  const detector = await import(new URL(`../${pkg.mermaid.detector}`, import.meta.url));
  await manifestHost.registerExternalDiagrams([{ manifest: pkg.mermaid, detector: detector.default,
    load: () => import(new URL(`../${pkg.mermaid.entry}`, import.meta.url)) }]);
  assert.equal((await manifestHost.parse(source)).diagramType, 'rcagent-pedigree');
});

test('actual Mermaid parse/render preserves every supplied pedigree field in accessible metadata', async () => {
  const mermaid = await instance();
  assert.equal((await mermaid.parse(source)).diagramType, 'rcagent-pedigree');
  const result = await renderStandalonePedigree(mermaid, 'actual-pedigree', source);
  assert.equal(result.diagramType, 'rcagent-pedigree');
  assert.deepEqual(result.warnings, []);
  assert.deepEqual(result.document, parsePedigree(source));
  assert.deepEqual(metadata(result.svg), result.document);
  const doc = xml(result.svg);
  assert.equal(doc.documentElement.getAttribute('id'), 'actual-pedigree');
  assert.equal(doc.documentElement.getAttribute('role'), 'img');
  assert.equal(doc.querySelectorAll('.pedigree-person').length, 4);
  assert.equal(doc.querySelectorAll('.pedigree-union').length, 1);
  assert.equal(doc.querySelectorAll('.pedigree-parentage').length, 4);
  assert.match(doc.querySelector('title').textContent, /Two-generation synthetic family/u);
  assert.match(doc.querySelector('desc').textContent, /synthetic/u);
  assertStandaloneSvg(result.svg);
});

test('retained prepare results and interleaved native renders have independent models and themes', async () => {
  const mermaid = await instance();
  const firstSource = source.replace('title "Synthetic pedigree"', 'title "Retained first"');
  const secondSource = source.replace('title "Synthetic pedigree"', 'title "Retained second"').replace('proband C', 'proband A');
  const first = await mermaid.prepare(firstSource);
  const second = await mermaid.prepare(secondSource);
  assert.notStrictEqual(first.parse.model, second.parse.model);
  assert.equal(first.parse.model.title, 'Retained first');
  assert.equal(second.parse.model.title, 'Retained second');
  assert.equal(first.parse.model.probandId, 'C');
  const rendered = mermaid.renderSync(firstSource, { id: 'retained-first' });
  assert.equal(metadata(rendered.svg).title, 'Retained first');
  const [dark, light] = await Promise.all([
    mermaid.render('interleaved-dark', secondSource, { config: { theme: 'dark' } }),
    mermaid.render('interleaved-light', firstSource, { config: { theme: 'default' } }),
  ]);
  assert.equal(metadata(dark.svg).probandId, 'A');
  assert.equal(metadata(light.svg).probandId, 'C');
  assert.equal(first.parse.model.title, 'Retained first');
  assert.equal(second.parse.model.probandId, 'A');
});

test('parse failures have bounded native diagnostics and cannot contaminate subsequent renders', async () => {
  const mermaid = await instance();
  await mermaid.parse(source);
  const bad = `${source}\nparent LOOP C -> A certainty=reported source=S1`;
  const failure = pedigreeDiagram.parse(bad);
  assert.equal(failure.model, null);
  assert.equal(failure.diagnostics[0].severity, 'error');
  assert.equal(failure.diagnostics[0].code, 'PEDIGREE_DOMAIN');
  assert.ok(failure.diagnostics[0].range.start >= 0);
  assert.ok(failure.diagnostics[0].range.end <= bad.length);
  assert.equal(await mermaid.parse(bad, { suppressErrors: true }), false);
  await assert.rejects(() => mermaid.render('invalid-pedigree', bad));
  const recovery = await renderStandalonePedigree(mermaid, 'recovery-pedigree', source, 'dark');
  assert.deepEqual(metadata(recovery.svg), parsePedigree(source));
  assert.notStrictEqual(pedigreeDiagram.parse(source).model, pedigreeDiagram.parse(source).model);
  const syntax = pedigreeDiagram.parse('pedigree-beta\ndata synthetic\ninvalid declaration');
  assert.equal(syntax.diagnostics[0].code, 'PEDIGREE_SYNTAX');
  assert.equal(syntax.diagnostics[0].range.start, 29);
});

test('standalone rejects host configuration before initialization and retains literal text', async () => {
  const calls = [];
  const fake = { initialize() { calls.push('initialize'); }, parse() { calls.push('parse'); } };
  for (const bad of [`---\nconfig: {}\n---\n${source}`, `%%{init: {}}%%\n${source}`, `%% \n {init: {}}%%\n${source}`]) {
    await assert.rejects(() => renderStandalonePedigree(fake, 'blocked', bad), /configuration\/frontmatter/u);
  }
  assert.deepEqual(calls, []);
  assert.throws(() => assertStandalonePedigreeSource(7), /source/u);
  assert.throws(() => assertStandalonePedigreeSource('x'.repeat(262145)), /source/u);
  const literal = source.replace('[Person A]', '<b>Literal & text</b>');
  const result = await renderStandalonePedigree(await instance(), 'literal-pedigree', literal);
  assert.equal(metadata(result.svg).persons[0].label, '<b>Literal & text</b>');
  assert.equal(xml(result.svg).querySelector('b'), null);
});

test('standalone checks generated SVG identity, resource scope, IDs and themes', async () => {
  for (const [id, theme] of [['bad id', 'default'], [7, 'default'], ['valid', 'custom']]) {
    await assert.rejects(() => renderStandalonePedigree({}, id, source, theme), /ID or theme/u);
  }
  for (const parsed of [false, { diagramType: 'flowchart-v2' }]) {
    await assert.rejects(() => renderStandalonePedigree({ initialize() {}, async parse() { return parsed; } }, 'valid', source), /pedigree extension/u);
  }
  assert.throws(() => assertStandaloneSvg(9), /SVG text/u);
  for (const svg of [
    '<svg>', '<html/>',
    '<svg xmlns="http://www.w3.org/2000/svg"><script>invalid()</script></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg"><image href="https://example.invalid/image.png"/></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg"><a href="https://example.invalid/"><text>Link</text></a></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg"><animate attributeName="opacity" from="0" to="1" dur="1s"/></svg>',
  ]) assert.throws(() => assertStandaloneSvg(svg));
});

test('CLI exports a real SVG and refuses to overwrite an existing output', async () => {
  const directory = await mkdtemp(join(tmpdir(), 'pedigree-cli-'));
  try {
    const input = join(directory, 'fixture.mmd');
    const output = join(directory, 'pedigree.svg');
    await writeFile(input, source);
    const script = new URL('../scripts/render.mjs', import.meta.url);
    const run = args => spawnSync(process.execPath, [script.pathname, ...args], { encoding: 'utf8', timeout: 20000 });
    const result = run([input, output, 'dark']);
    assert.equal(result.status, 0, result.stderr);
    assert.deepEqual(metadata(await readFile(output, 'utf8')), parsePedigree(source));
    assert.equal(run([input, output]).status, 1);
    assert.equal(run([]).status, 2);
    await writeFile(input, 'pedigree-beta\ninvalid');
    assert.equal(run([input, join(directory, 'invalid.svg')]).status, 1);
  } finally { await rm(directory, { recursive: true, force: true }); }
});
