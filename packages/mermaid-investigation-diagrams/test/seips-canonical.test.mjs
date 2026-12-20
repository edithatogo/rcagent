import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { JSDOM } from 'jsdom';
import { validateCanonicalView, canonicalSourceKind, renderCanonicalView } from '../dist/canonical-view.js';
import { parseDiagram } from '../dist/parser.js';
import { analyseSeips, seips } from '../dist/seips.js';

const dom = new JSDOM('<!doctype html><html><body></body></html>');
globalThis.window = dom.window;
globalThis.document = dom.window.document;
globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
const { default: mermaid } = await import('mermaid');
const { decodeEntities } = await import('mermaid/dist/chunks/mermaid.core/chunk-OWCVCYLK.mjs');
mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', flowchart: { htmlLabels: false } });
await mermaid.registerExternalDiagrams([seips]);

function literal(value) {
  const parsed = new dom.window.DOMParser().parseFromString('<text>' + decodeEntities(value) + '</text>', 'image/svg+xml');
  assert.equal(parsed.querySelector('parsererror'), null);
  return parsed.documentElement.textContent;
}

const fixtures = [
  ['seips_2006.json', 'seips-2006-subset-1', 'extension'],
  ['seips_2_0.json', 'seips-2.0-2013-1', 'flowchart'],
  ['seips_3_0.json', 'seips-3.0-2020-1', 'flowchart'],
];

for (const [filename, profile, kind] of fixtures) test('Python ' + filename + ' preserves complete supplied nodes and relationships through the actual parser', async () => {
  // Required Python producer output: a missing edition is a failure, not a skip.
  const view = JSON.parse(await readFile(new URL('../examples/canonical/' + filename, import.meta.url), 'utf8'));
  assert.equal(view.method, 'seips');
  assert.equal(view.profile, profile);
  assert.deepEqual(await validateCanonicalView(view), view);
  assert.equal(canonicalSourceKind(view.mermaid), kind);
  const diagram = await mermaid.mermaidAPI.getDiagramFromText(view.mermaid);
  const bindings = view.reading.bindings;
  const relationships = view.reading.relationships;
  assert.ok(bindings.length > 0);
  assert.ok(relationships.length > 0);
  assert.equal(new Set(bindings.map(binding => binding.id)).size, bindings.length);
  if (kind === 'flowchart') {
    assert.equal(diagram.type, 'flowchart-v2');
    assert.deepEqual([...diagram.db.getVertices()].map(([id, vertex]) => [id, literal(vertex.text)]),
      bindings.map(binding => [binding.id, binding.display_label]));
    assert.deepEqual(diagram.db.getEdges().map(edge => [edge.start, edge.end, literal(edge.text), edge.stroke]),
      relationships.map(edge => [edge.from_id, edge.to_id, edge.meaning, 'dotted']));
  } else {
    assert.equal(diagram.type, 'rcagent-seips');
    assert.ok(bindings.some(binding => binding.display_label.includes('; style observations; "quoted account"')));
    assert.ok(bindings.some(binding => binding.display_label.includes('Literal markers #65; and #amp; retained.')));
    // The extension exposes its parser/validator publicly, not Mermaid's private model storage.
    const model = parseDiagram(view.mermaid, 'seips');
    assert.deepEqual(analyseSeips(model), {});
    assert.deepEqual(model.nodes.map(node => [node.id, node.label]),
      bindings.map(binding => [binding.id, binding.display_label]));
    assert.deepEqual(model.edges.map(edge => [edge.from, edge.to, edge.label, edge.attributes.kind]),
      relationships.map(edge => [edge.from_id, edge.to_id, edge.meaning, edge.kind]));
  }
});

for (const theme of ['default', 'dark']) test('SEIPS 2006 canonical host preserves visible labels and source metadata in ' + theme + ' SVG', async () => {
  const view = JSON.parse(await readFile(new URL('../examples/canonical/seips_2006.json', import.meta.url), 'utf8'));
  const rendered = await renderCanonicalView(mermaid, 'seips-canonical-functional-' + theme, view, theme);
  const svg = new JSDOM(rendered.svg, { contentType: 'image/svg+xml' }).window.document;
  const normalise = value => value.replace(/\s+/gu, ' ').trim();
  const text = element => [...element.querySelectorAll('text')].map(node => {
    const spans = [...node.querySelectorAll('tspan')];
    return spans.length ? spans.map(span => span.textContent).join(' ') : node.textContent;
  }).join(' ');
  assert.equal(svg.querySelectorAll('[data-node-id]').length, view.reading.bindings.length);
  for (const binding of view.reading.bindings) {
    const node = svg.querySelector('[data-node-id="' + binding.id + '"]');
    assert.ok(node);
    assert.ok(normalise(text(node)).includes(normalise(binding.display_label)));
  }
  assert.equal(svg.querySelectorAll('[data-edge-id]').length, view.reading.relationships.length);
  for (const [index, relationship] of view.reading.relationships.entries()) {
    const edge = svg.querySelector('[data-edge-id="e' + index + '"]');
    assert.ok(edge);
    assert.equal(edge.getAttribute('data-from'), relationship.from_id);
    assert.equal(edge.getAttribute('data-to'), relationship.to_id);
    assert.ok(normalise(text(edge)).includes(normalise(relationship.meaning)));
  }
  assert.deepEqual(JSON.parse(svg.querySelector('desc[data-canonical-view]').textContent), view);
  // JSDOM exercises actual SVG construction only. No geometry APIs are mocked,
  // and browser layout, font metrics and accessibility remain hosted gates.
});
