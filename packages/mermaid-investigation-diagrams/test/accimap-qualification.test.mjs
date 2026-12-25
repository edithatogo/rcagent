import assert from 'node:assert/strict';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { accimapQualificationFixtures } from './accimap-qualification-fixtures.mjs';
import { parseDiagram } from '../dist/parser.js';
import { analyseAccimap } from '../dist/accimap.js';
import { registerInvestigationDiagrams, renderStandaloneInvestigationDiagram } from '../dist/index.js';

for (const fixture of accimapQualificationFixtures) test(`AcciMap DOM export preserves ${fixture.name}`, async () => {
  const model = parseDiagram(fixture.source, 'accimap');
  assert.deepEqual(analyseAccimap(model), {});
  if (fixture.name === 'bounded-complexity-128-256') {
    assert.equal(model.nodes.length, 128);
    assert.equal(model.edges.length, 256);
  }
  const dom = new JSDOM('<!doctype html><html><body></body></html>');
  globalThis.window = dom.window; globalThis.document = dom.window.document;
  globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
  const { default: mermaid } = await import('mermaid');
  await registerInvestigationDiagrams(mermaid);
  const result = await renderStandaloneInvestigationDiagram(mermaid, `accimap-${fixture.name}`, fixture.source, 'default');
  const document = new dom.window.DOMParser().parseFromString(result.svg, 'image/svg+xml');
  assert.equal(result.diagramType, 'rcagent-accimap');
  assert.deepEqual(JSON.parse(document.querySelector('desc[data-source-metadata="true"]').textContent), { kind: 'accimap', source: model, analysis: {} });
  assert.deepEqual([...document.querySelectorAll('[data-node-id]')].map(node => node.getAttribute('data-node-id')).sort(), model.nodes.map(node => node.id).sort());
  assert.deepEqual([...document.querySelectorAll('[data-edge-id]')].map(edge => edge.getAttribute('data-edge-id')), model.edges.map(edge => edge.id));
  assert.deepEqual([...document.querySelectorAll('[data-level]')].map(level => level.getAttribute('aria-label')), model.options.levels);
  for (const edge of model.edges) {
    const group = document.querySelector(`[data-edge-id="${edge.id}"]`);
    const uncertain = ['unknown', 'hypothesis', 'unassessed', 'contested'].includes(edge.attributes.status);
    assert.equal(group.querySelector('path').hasAttribute('stroke-dasharray'), uncertain);
    assert.match(group.getAttribute('aria-label'), new RegExp(`status: "${edge.attributes.status}"`));
  }
  assert.equal(document.querySelectorAll('script,foreignObject,image,a,iframe').length, 0);
  // DOM export checks preserve semantics. Only the separately hosted suite measures layout.
  const exported = new dom.window.XMLSerializer().serializeToString(document.documentElement);
  const imported = new dom.window.DOMParser().parseFromString(exported, 'image/svg+xml');
  assert.equal(imported.documentElement.getAttribute('viewBox'), document.documentElement.getAttribute('viewBox'));
  assert.equal(imported.querySelector('desc[data-source-metadata="true"]').textContent, document.querySelector('desc[data-source-metadata="true"]').textContent);
});
