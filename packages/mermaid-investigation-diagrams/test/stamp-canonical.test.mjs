import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { JSDOM } from 'jsdom';
import { wrappedTextMatches } from './helpers/wrapped-text.mjs';
import { validateCanonicalMethodView, renderCanonicalView, registerInvestigationDiagrams } from '../dist/index.js';

const dom = new JSDOM('<!doctype html><html><body></body></html>');
globalThis.window = dom.window; globalThis.document = dom.window.document;
globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
const { default: mermaid } = await import('mermaid');
await registerInvestigationDiagrams(mermaid);
const fixtures = [['stamp_structure.json', 'STAMP'], ['stamp_cast.json', 'CAST'], ['stamp_stpa.json', 'STPA']];
const normalise = value => value.replace(/\s+/gu, ' ').trim();
const visibleText = element => [...element.querySelectorAll('text')].map(node => {
  const spans = [...node.querySelectorAll('tspan')];
  return spans.length ? spans.map(span => span.textContent).join(' ') : node.textContent;
}).join(' ');

for (const [filename, mode] of fixtures) test('Python ' + filename + ' survives public control-structure admission and actual Mermaid SVG', async () => {
  const original = JSON.parse(await readFile(new URL('../examples/canonical/' + filename, import.meta.url), 'utf8'));
  const { view, model, analysis, sourceKind } = await validateCanonicalMethodView(original);
  assert.deepEqual(view, original);
  assert.equal(view.method, 'stamp'); assert.equal(view.profile, 'mit-control-worksheet-1');
  assert.equal(view.reading.mode, mode); assert.equal(model.options.mode, mode);
  assert.equal(sourceKind, 'extension'); assert.deepEqual(analysis, {});
  assert.deepEqual(model.nodes.map(node => [node.id, node.label]),
    view.reading.bindings.map(binding => [binding.id, binding.display_label]));
  assert.deepEqual(model.edges.map(edge => [edge.id, edge.from, edge.to, edge.label, edge.attributes.kind]),
    view.reading.relationships.map(edge => [edge.id, edge.from_id, edge.to_id, edge.meaning, edge.kind]));
  assert.equal((await mermaid.parse(view.mermaid)).diagramType, 'rcagent-stamp');
  for (const theme of ['default', 'dark']) {
    const rendered = await renderCanonicalView(mermaid, 'stamp-canonical-' + mode + '-' + theme, view, theme);
    assert.equal(rendered.diagramType, 'rcagent-stamp');
    const document = new JSDOM(rendered.svg, { contentType: 'image/svg+xml' }).window.document;
    assert.equal(document.querySelectorAll('[data-node-id]').length, model.nodes.length);
    for (const binding of view.reading.bindings) {
      const item = document.querySelector('[data-node-id="' + binding.id + '"]');
      assert.ok(item);
      const label = item.querySelectorAll('text')[1];
      assert.ok(wrappedTextMatches([...label.querySelectorAll('tspan')].map(span => span.textContent), binding.display_label));
      assert.ok(item.getAttribute('aria-label').includes(binding.display_label));
    }
    assert.equal(document.querySelectorAll('[data-edge-id]').length, model.edges.length);
    for (const edge of view.reading.relationships) {
      const item = document.querySelector('[data-edge-id="' + edge.id + '"]');
      assert.ok(item);
      assert.equal(item.getAttribute('data-from'), edge.from_id);
      assert.equal(item.getAttribute('data-to'), edge.to_id);
      assert.equal(item.getAttribute('data-control-kind'), edge.kind);
      const expected = '[' + edge.id + '] ' + edge.meaning + ' | kind: ' + edge.kind + ' | status: ' + edge.status;
      assert.ok(wrappedTextMatches([...item.querySelectorAll('text.edge-label tspan')].map(span => span.textContent), expected));
      assert.ok(item.getAttribute('aria-label').includes(edge.meaning));
      if (edge.kind === 'feedback') assert.ok(item.querySelector('path[stroke-dasharray]'));
    }
    const visible = normalise(visibleText(document.documentElement));
    assert.ok(visible.includes(mode === 'CAST' ? 'Supplied control contributions' : 'Unsafe control actions'));
    assert.deepEqual(JSON.parse(document.querySelector('desc[data-canonical-view]').textContent), view);
    const source = JSON.parse(document.querySelector('desc[data-source-metadata]').textContent);
    assert.deepEqual(source.source, model);
    assert.deepEqual(source.analysis, analysis);
    assert.equal(document.querySelectorAll('script,foreignObject,image,a').length, 0);
  }
  // Actual construction in JSDOM; no geometry mocks. Real layout remains hosted.
});
