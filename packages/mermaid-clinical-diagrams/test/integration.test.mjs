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

// CM01.7 / PM-N01–04: literal expectations through the native public API.
test('native supplied measurer changes wrapping and vertical bounds independently', async () => {
  async function measured(width, lineHeight, type = 'pedigree') {
    const calls = { width: 0, metrics: 0 };
    const measurer = { id: `synthetic-${width}-${lineHeight}`,
      width(text) { calls.width += 1; return Array.from(text).length * width; },
      metrics() { calls.metrics += 1; return { ascent: lineHeight * 0.75, descent: lineHeight * 0.25, lineHeight }; },
    };
    const mermaid = await instance();
    mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', measurer });
    const result = await mermaid.render(`measured-${type}-${width}-${lineHeight}`, type === 'pedigree' ? source : 'flowchart TD\nA[Positive control]-->B[Native measuring]');
    return { result, calls, spans: xml(result.svg).querySelectorAll('tspan').length };
  }
  const narrow = await measured(6, 20);
  const wide = await measured(18, 20);
  const tall = await measured(6, 40);
  const control = await measured(6, 20, 'flowchart');
  assert.ok(control.calls.width > 0 && control.calls.metrics > 0, 'native positive control');
  for (const run of [narrow, wide, tall]) {
    assert.ok(run.calls.width > 0 && run.calls.metrics > 0, 'both native measuring operations must be used');
    assert.deepEqual(metadata(run.result.svg), parsePedigree(source));
  }
  assert.ok(wide.spans > narrow.spans, 'width alone changes wrapping');
  assert.ok(wide.result.height > narrow.result.height, 'width alone changes total geometry');
  assert.equal(tall.spans, narrow.spans, 'metrics alone do not change wrapping');
  assert.ok(tall.result.height > narrow.result.height, 'metrics alone change total geometry');
});

test('native child identifiers retain the exact context prefix and resolve accessible references', async () => {
  const mermaid = await instance();
  const sets = [];
  for (const id of ['prefix-audit-A', 'prefix-audit-B']) {
    const { svg } = await mermaid.render(id, source);
    const document = xml(svg);
    assert.equal(document.documentElement.id, id);
    const children = [...document.querySelectorAll('[id]')].filter(node => node !== document.documentElement).map(node => node.id);
    assert.ok(children.length >= 2);
    assert.ok(children.every(child => child.startsWith(id)), JSON.stringify(children));
    assert.equal(new Set(children).size, children.length);
    for (const element of document.querySelectorAll('[aria-labelledby], [aria-describedby]')) {
      for (const attribute of ['aria-labelledby', 'aria-describedby']) for (const reference of (element.getAttribute(attribute) ?? '').split(/\s/u).filter(Boolean)) {
        assert.ok(document.getElementById(reference), `unresolved ${reference}`);
      }
    }
    sets.push(new Set(children));
  }
  assert.equal([...sets[0]].filter(id => sets[1].has(id)).length, 0);
});

test('native literal spacing keeps the SVG policy for repeated and wrap-edge spaces', async () => {
  const mermaid = await instance();
  const label = '  Alpha  Beta  Gamma  Delta  Epsilon  Zeta  ';
  const literal = source.replace('[Person A]', label);
  const result = await mermaid.render('literal-space-policy', literal);
  const document = xml(result.svg);
  const labels = [...document.querySelectorAll('text.pedigree-label')];
  assert.ok(labels.length > 0);
  assert.ok(labels.every(element => element.getAttributeNS('http://www.w3.org/XML/1998/namespace', 'space') === 'preserve'));
  const lines = [...document.querySelectorAll('.pedigree-person[data-id="A"] > text.pedigree-label tspan')].map(span => span.textContent);
  assert.ok(lines.some(line => line.startsWith(' ') || line.endsWith(' ')), 'wrap-edge spaces remain literal');
  assert.ok(lines.join('').includes(label), 'repeated and edge spaces survive wrapping');
  assert.equal(metadata(result.svg).persons[0].label, label);
});

test('native frontmatter and directives preserve original source positions and supplied fields', async () => {
  const mermaid = await instance();
  const preamble = '---\r\ntitle: "Synthetic Ω title"\r\nconfig:\r\n  theme: dark\r\n---\r\n';
  const native = `${preamble}${source}`;
  const prepared = await mermaid.prepare(native);
  assert.deepEqual(prepared.parse.model, parsePedigree(source));
  assert.ok(prepared.parse.statements.every(statement => statement.range.start >= preamble.length));
  const rendered = await mermaid.render('native-frontmatter', native);
  assert.deepEqual(metadata(rendered.svg), parsePedigree(source));
  assert.equal(xml(rendered.svg).querySelector('.pedigree-background').getAttribute('fill'), '#101827');
  const bad = `${native}\ninvalid declaration`;
  await assert.rejects(() => mermaid.prepare(bad), error => {
    assert.equal(error.code, 'SYNTAX');
    assert.equal(error.offset, bad.indexOf('invalid declaration'));
    assert.ok(error.diagnostics.some(diagnostic => diagnostic.code === 'PEDIGREE_SYNTAX'));
    return true;
  });
  const directive = `%%{init: {\n  "theme": "dark"\n}}%%\n${source}`;
  assert.deepEqual(metadata((await mermaid.render('native-directive', directive)).svg), parsePedigree(source));
  const literal = source.replace('[Person A]', 'Literal %%{wrap}%% text');
  assert.equal(metadata((await mermaid.render('native-literal', literal)).svg).persons[0].label, 'Literal %%{wrap}%% text');
});

test('native presentation changes font geometry and checked colours and diagnoses unsupported variables', async () => {
  const mermaid = await instance();
  const standard = await mermaid.render('presentation-default', source);
  const custom = await mermaid.render('presentation-custom', source, { config: {
    theme: 'base', fontFamily: 'serif', themeVariables: {
      fontSize: '30px', primaryColor: '#ffeecc', primaryTextColor: '#001122', lineColor: '#112233',
    },
  } });
  const document = xml(custom.svg);
  const labels = [...document.querySelectorAll('.pedigree-person > text.pedigree-label')];
  assert.ok(labels.length > 0);
  assert.ok(labels.every(label => label.getAttribute('font-family') === 'serif'));
  assert.ok(labels.every(label => label.getAttribute('font-size') === '30'));
  assert.ok(labels.every(label => label.getAttribute('fill') === '#001122'));
  assert.equal(document.querySelector('.pedigree-glyph').getAttribute('stroke'), '#112233');
  assert.equal(document.querySelector('.pedigree-glyph').getAttribute('fill'), '#ffeecc');
  assert.ok(custom.height > standard.height);
  assert.deepEqual(metadata(custom.svg), parsePedigree(source));
  assert.deepEqual(custom.warnings, []);
  const partitionSource = await readFile(new URL('../examples/multiple-conditions.mmd', import.meta.url), 'utf8');
  const partitions = xml((await mermaid.render('presentation-partitions', partitionSource, { config: {
    fontFamily: 'serif', themeVariables: { primaryColor: '#ffeecc' },
  } })).svg);
  const markers = [...partitions.querySelectorAll('.pedigree-condition-marker')];
  assert.ok(markers.length > 0);
  assert.ok(markers.every(marker => marker.closest('.pedigree-people').getAttribute('font-family') === 'serif'));
  const openSectors = [...partitions.querySelectorAll('.pedigree-condition:not(.condition-present) > .pedigree-condition-sector')];
  assert.equal(openSectors.length, 8);
  assert.ok(openSectors.every(sector => sector.getAttribute('fill') === '#ffeecc'));
  const unsupported = await mermaid.render('presentation-unsupported', source, { config: { themeVariables: { tertiaryColor: '#abcdef' } } });
  assert.ok(unsupported.warnings.some(warning => warning.code === 'PEDIGREE_PRESENTATION_UNSUPPORTED' && warning.path === 'themeVariables.tertiaryColor'));
});

for (const fontSize of [12, 24]) test(`native proband marker remains distinct from ${fontSize}px body labels`, async () => {
  const mermaid = await instance();
  const config = { theme: 'base', fontFamily: 'serif', themeVariables: {
    fontSize: `${fontSize}px`, primaryTextColor: '#001122',
  } };
  const rendered = await mermaid.render(`marker-role-${fontSize}`, source, { config });
  const document = xml(rendered.svg);
  const labels = [...document.querySelectorAll('.pedigree-person text.pedigree-label')];
  assert.ok(labels.length >= parsePedigree(source).persons.length);
  assert.deepEqual([...new Set(labels.map(label => label.getAttribute('font-size')))], [String(fontSize)]);
  const group = document.querySelector('.pedigree-person[data-id="C"] .pedigree-proband');
  assert.ok(group, 'the declared proband keeps its semantic group');
  const marker = group.querySelector('text.pedigree-proband-marker');
  assert.ok(marker, 'the proband marker has a distinct typography role');
  assert.equal(marker.textContent, 'P');
  assert.equal(marker.getAttribute('font-size'), '14');
  assert.equal(marker.getAttribute('font-family'), 'serif');
  assert.equal(marker.getAttribute('fill'), '#001122');
  assert.equal(marker.getAttribute('font-weight'), 'bold');
  assert.equal(group.querySelectorAll('text.pedigree-label').length, 0);
  assert.deepEqual(metadata(rendered.svg), parsePedigree(source));
  const withoutProband = source.replace('\nproband C', '');
  const absent = xml((await mermaid.render(`marker-absent-${fontSize}`, withoutProband, { config })).svg);
  assert.equal(absent.querySelectorAll('.pedigree-proband, .pedigree-proband-marker').length, 0);
});

test('native presentation fallbacks are explicit and invalid measuring results fail before output', async () => {
  const mermaid = await instance();
  const oversized = await mermaid.render('unsupported-font-size', source, { config: { themeVariables: { fontSize: '96px' } } });
  assert.ok(oversized.warnings.some(warning => warning.code === 'PEDIGREE_PRESENTATION_UNSUPPORTED' && warning.path === 'themeVariables.fontSize'));
  assert.equal(xml(oversized.svg).querySelector('.pedigree-label').getAttribute('font-size'), '14');
  const reflow = await mermaid.render('unsupported-reflow', source, { availableWidth: 300, config: { theme: 'forest' } });
  for (const path of ['availableWidth', 'theme']) assert.ok(reflow.warnings.some(warning => warning.code === 'PEDIGREE_PRESENTATION_UNSUPPORTED' && warning.path === path));
  for (const [label, width, metrics, message] of [
    ['negative-width', () => -1, () => ({ ascent: 14, descent: 6, lineHeight: 20 }), /Invalid native pedigree text width/u],
    ['invalid-metrics', () => 9, () => ({ ascent: NaN, descent: 6, lineHeight: 20 }), /Invalid native pedigree font metrics/u],
    ['oversize-grapheme', () => 2000, () => ({ ascent: 14, descent: 6, lineHeight: 20 }), /grapheme exceeds its text box/u],
  ]) {
    const host = await instance();
    host.initialize({ startOnLoad: false, securityLevel: 'strict', measurer: { id: label, width, metrics } });
    await assert.rejects(() => host.render(label, source), message);
  }
  assert.throws(() => pedigreeDiagram.layout(null, {}), /Missing pedigree parsed model/u);
});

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
