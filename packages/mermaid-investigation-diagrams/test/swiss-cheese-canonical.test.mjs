import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { JSDOM } from 'jsdom';
import { validateCanonicalView, canonicalSourceKind, renderCanonicalView } from '../dist/canonical-view.js';
import { parseDiagram } from '../dist/parser.js';
import { analyseSwisscheese, swisscheese } from '../dist/swisscheese.js';

const dom = new JSDOM('<!doctype html><html><body></body></html>');
globalThis.window = dom.window;
globalThis.document = dom.window.document;
globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
const { default: mermaid } = await import('mermaid');
const { decodeEntities } = await import('mermaid/dist/chunks/mermaid.core/chunk-OWCVCYLK.mjs');
mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', flowchart: { htmlLabels: false } });
await mermaid.registerExternalDiagrams([swisscheese]);

function literal(value) {
  const parsed = new dom.window.DOMParser().parseFromString('<text>' + decodeEntities(value) + '</text>', 'image/svg+xml');
  assert.equal(parsed.querySelector('parsererror'), null);
  return parsed.documentElement.textContent;
}
const load = async name => JSON.parse(await readFile(new URL('../examples/canonical/' + name, import.meta.url), 'utf8'));
const fixtures = [
  ['swiss_cheese.json', 'swisscheese_beta', 'extension'],
  ['swiss_cheese_flowchart.json', 'flowchart', 'flowchart'],
];

for (const [filename, presentation, kind] of fixtures) test(filename + ' preserves supplied barriers, placements and links through the actual Mermaid parser', async () => {
  const view = await load(filename);
  assert.equal(view.method, 'swiss_cheese');
  assert.equal(view.profile, 'reason-2000-defence-layers-1');
  assert.deepEqual(await validateCanonicalView(view), view);
  assert.equal(view.reading.presentation, presentation);
  assert.equal(canonicalSourceKind(view.mermaid), kind);
  const { bindings, relationships } = view.reading;
  assert.equal(bindings.length, 5);
  assert.equal(relationships.length, 8);
  assert.equal(view.reading.unique_barrier_count, 3);
  assert.equal(view.reading.unique_factor_count, 2);
  assert.equal(view.reading.unique_action_count, 1);
  assert.equal(view.reading.placement_count, 5);
  assert.equal(view.reading.sequence_count, 5);
  assert.equal(view.reading.trajectory_count, 3);
  assert.deepEqual(bindings.map(b => b.order), [10, 30, 70, 100, 900]);
  assert.ok(bindings.every(b => b.canonical_id === null));
  assert.ok(bindings.some(b => b.display_label.includes('#35;')));
  for (const binding of bindings.filter(b => b.action_ids.length)) {
    assert.ok(binding.display_label.includes('Stored action residual risk: unassessed'));
    assert.ok(binding.display_label.includes('effectiveness_state: pending_evidence'));
  }
  const diagram = await mermaid.mermaidAPI.getDiagramFromText(view.mermaid);
  if (kind === 'flowchart') {
    assert.equal(diagram.type, 'flowchart-v2');
    assert.deepEqual([...diagram.db.getVertices()].map(([id, vertex]) => [id, literal(vertex.text)]),
      bindings.map(binding => [binding.id, binding.display_label]));
    assert.deepEqual(diagram.db.getEdges().map(edge => [edge.start, edge.end, literal(edge.text), edge.stroke]),
      relationships.map(edge => [edge.from_id, edge.to_id, edge.meaning, 'dotted']));
  } else {
    assert.equal(diagram.type, 'rcagent-swisscheese');
    const model = parseDiagram(view.mermaid, 'swisscheese');
    assert.deepEqual(analyseSwisscheese(model), {});
    assert.deepEqual(model.nodes.map(node => [node.id, node.type, node.label, node.attributes.order, node.attributes.status,
      Object.hasOwn(node.attributes, 'gap'), node.attributes.gap ?? null]),
    bindings.map(b => [b.id, 'layer', b.display_label, b.order, b.status, b.gap_present, b.gap]));
    assert.deepEqual(model.edges.map(edge => [edge.id, edge.from, edge.to, edge.label, edge.attributes.kind, edge.attributes.status]),
      relationships.map(edge => [edge.id, edge.from_id, edge.to_id, edge.meaning, edge.kind, edge.status]));
  }
});

test('explicit presentation choice preserves the same barrier identities and source assessments', async () => {
  const external = await load('swiss_cheese.json');
  const flowchart = await load('swiss_cheese_flowchart.json');
  const { presentation: a, ...left } = external.reading;
  const { presentation: b, ...right } = flowchart.reading;
  assert.notEqual(a, b);
  assert.deepEqual(left, right);
  assert.notEqual(external.view_fingerprint, flowchart.view_fingerprint);
  assert.deepEqual(external.reading.barrier_bindings, flowchart.reading.barrier_bindings);
});

for (const theme of ['default', 'dark']) test('Swiss-cheese actual SVG construction retains labels, gap uncertainty and metadata in ' + theme, async () => {
  const view = await load('swiss_cheese.json');
  const rendered = await renderCanonicalView(mermaid, 'swiss-canonical-functional-' + theme, view, theme);
  const svg = new JSDOM(rendered.svg, { contentType: 'image/svg+xml' }).window.document;
  // Compare all non-whitespace characters after physical line wrapping. The parser
  // and accessible labels above/below separately require the exact literal text.
  const compact = value => value.replace(/\s/gu, '');
  const visible = element => [...element.querySelectorAll('text')].map(text => text.textContent).join('');
  assert.equal(svg.querySelectorAll('[data-node-id]').length, 5);
  for (const binding of view.reading.bindings) {
    const node = svg.querySelector('[data-node-id="' + binding.id + '"]');
    assert.ok(node);
    assert.ok(node.getAttribute('aria-label').includes(binding.display_label));
    assert.ok(compact(visible(node)).includes(compact(binding.display_label)));
    assert.equal(node.getAttribute('data-order'), String(binding.order));
    assert.equal(node.getAttribute('data-gap-position'), binding.gap === null ? null : String(binding.gap));
    const plate = node.querySelector('[data-symbol="defence-layer"]');
    assert.equal(plate.hasAttribute('stroke-dasharray'), binding.gap === null);
    if (binding.gap === null) assert.ok([...node.querySelectorAll('text')].some(text => text.textContent === '?'));
  }
  const nodes = new Map(view.reading.bindings.map(b => [b.id, b]));
  assert.equal(svg.querySelectorAll('[data-edge-id]').length, 8);
  for (const edge of view.reading.relationships) {
    const element = svg.querySelector('[data-edge-id="' + edge.id + '"]');
    assert.ok(element);
    assert.equal(element.getAttribute('data-from'), edge.from_id);
    assert.equal(element.getAttribute('data-to'), edge.to_id);
    assert.equal(element.getAttribute('data-relationship-kind'), edge.kind);
    const alignment = edge.kind === 'sequence' ? 'not-applicable' :
      nodes.get(edge.from_id).gap === null || nodes.get(edge.to_id).gap === null ? 'unknown' : 'supplied-positions';
    assert.equal(element.getAttribute('data-gap-alignment'), alignment);
    assert.ok(compact(visible(element)).includes(compact(edge.meaning)));
  }
  assert.deepEqual(JSON.parse(svg.querySelector('desc[data-canonical-view]').textContent), view);
  // Functional DOM construction only: no geometry mocks and no browser claim.
});
