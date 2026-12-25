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

test('Python Yorkshire fixture retains every complete factor and taxonomy label through the actual flowchart parser', async () => {
  const view = JSON.parse(await readFile(new URL('../examples/canonical/yorkshire.json', import.meta.url), 'utf8'));
  assert.equal(view.method, 'yorkshire');
  assert.equal(view.profile, 'ycff-improvement-academy-checklist-1');
  assert.deepEqual(await validateCanonicalView(view), view);
  assert.equal(canonicalSourceKind(view.mermaid), 'flowchart');
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', flowchart: { htmlLabels: false } });
  const diagram = await mermaid.mermaidAPI.getDiagramFromText(view.mermaid);
  assert.equal(diagram.type, 'flowchart-v2');
  const labels = [...diagram.db.getVertices().values()].map(vertex => {
    const parsed = new dom.window.DOMParser().parseFromString('<text>' + decodeEntities(vertex.text) + '</text>', 'image/svg+xml');
    assert.equal(parsed.querySelector('parsererror'), null);
    return parsed.documentElement.textContent;
  });
  const expected = view.reading.bindings.map(binding => binding.display_label);
  assert.deepEqual(labels.toSorted(), expected.toSorted());
  assert.ok(view.reading.placement_count > view.reading.classified_factor_count);
  assert.ok(view.reading.unclassified_factor_ids.length > 0);
  const factors = view.reading.bindings.filter(binding => binding.kind === 'factor');
  assert.equal(factors.length, view.reading.unique_factor_count);
  assert.equal(new Set(factors.map(binding => binding.canonical_id)).size, factors.length);
  assert.equal(view.reading.bindings.filter(binding => binding.kind === 'category').length, 15);
  assert.equal(view.reading.bindings.filter(binding => binding.kind === 'group').length, 5);
  assert.ok(view.reading.missing_assessment_category_ids.length > 0);
  assert.ok(view.reading.differing_assessment_category_ids.length > 0);
  assert.equal(view.reading.findings_promoted, false);
  assert.equal(view.reading.causal_effect_estimated, false);
});
