import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { JSDOM } from 'jsdom';
import { validateCanonicalView, canonicalSourceKind } from '../dist/canonical-view.js';

const dom = new JSDOM('<!doctype html><html><body></body></html>');
globalThis.window = dom.window;
globalThis.document = dom.window.document;
const { default: mermaid } = await import('mermaid');
const { decodeEntities } = await import('mermaid/dist/chunks/mermaid.core/chunk-OWCVCYLK.mjs');

function literal(value) {
  const parsed = new dom.window.DOMParser().parseFromString('<text>' + decodeEntities(value) + '</text>', 'image/svg+xml');
  assert.equal(parsed.querySelector('parsererror'), null);
  return parsed.documentElement.textContent;
}

test('Python HFACS 2000 fixture preserves the fixed hierarchy and every complete attributed mapping', async () => {
  const view = JSON.parse(await readFile(new URL('../examples/canonical/hfacs_2000.json', import.meta.url), 'utf8'));
  assert.equal(view.method, 'hfacs');
  assert.equal(view.profile, 'hfacs-faa-2000-taxonomy-1');
  assert.deepEqual(await validateCanonicalView(view), view);
  assert.equal(canonicalSourceKind(view.mermaid), 'flowchart');
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', flowchart: { htmlLabels: false } });
  const diagram = await mermaid.mermaidAPI.getDiagramFromText(view.mermaid);
  assert.equal(diagram.type, 'flowchart-v2');
  const reading = view.reading;
  assert.deepEqual([...diagram.db.getVertices()].map(([id, vertex]) => [id, literal(vertex.text)]),
    reading.bindings.map(binding => [binding.id, binding.display_label]));
  assert.deepEqual(diagram.db.getEdges().map(edge => [edge.start, edge.end, literal(edge.text), edge.stroke]),
    reading.relationships.map(edge => [edge.from_id, edge.to_id, edge.meaning, 'dotted']));
  for (const [kind, count] of [['level', 4], ['group', 4], ['category', 17]]) {
    const rows = reading.bindings.filter(binding => binding.kind === kind);
    assert.equal(rows.length, count);
    assert.equal(new Set(rows.map(binding => binding.taxonomy_id)).size, count);
  }
  const factors = reading.bindings.filter(binding => binding.kind === 'factor');
  assert.equal(factors.length, reading.unique_factor_count);
  assert.equal(new Set(factors.map(binding => binding.canonical_id)).size, factors.length);
  assert.ok(reading.placement_count > reading.mapped_factor_count);
  assert.ok(reading.unmapped_factor_ids.length > 0);
  assert.ok(reading.not_classifiable_mapping_count > 0);
  assert.ok(reading.ambiguous_mapping_count > 0);
  assert.ok(reading.unmapped_category_ids.length > 0);
});
