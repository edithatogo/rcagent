import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { JSDOM } from 'jsdom';
import { parseDiagram } from '../dist/parser.js';
import { analyseAccimap, accimap } from '../dist/accimap.js';

const source = `accimap-beta
option levels=["Policy","Service governance","Local work","Equipment and setting"]
node policy factor "Declared policy context" level=1
node routing factor "Routing arrangement" level=3 status=contested evidence=["synthetic-A"] counterevidence=["synthetic-B"]
node late event "Notification unavailable" level=3
node setting factor "Notification terminal" level=4
node unresolved factor "Unlinked question" level=4 status=unknown
edge d policy -> routing "Declared dependency" kind=dependency
edge c routing -> late "Proposed contribution" kind=causal status=hypothesis
edge x setting -> routing "Equipment context" kind=context`;
const make = () => parseDiagram(source, 'accimap');

test('AcciMap preserves explicit levels, edge meanings, contested evidence and disconnected factors', () => {
  const model = make(); const before = structuredClone(model);
  assert.deepEqual(analyseAccimap(model), {});
  assert.deepEqual(model, before);
  assert.equal(model.nodes.filter(node => node.attributes.level === 2).length, 0);
});

test('AcciMap accepts same-level, skipped-level, upward and cyclic explicit relationships', () => {
  const model = make();
  model.edges.push({ id: 'return', from: 'late', to: 'policy', label: 'Feedback hypothesis', attributes: { kind: 'causal', status: 'hypothesis' } });
  assert.deepEqual(analyseAccimap(model), {});
});

test('AcciMap permits a partial inventory without invented events or relationships', () => {
  const model = parseDiagram('accimap-beta\noption levels=["Governance","Work"]\nnode item factor "Declared factor" level=2');
  assert.deepEqual(analyseAccimap(model), {});
  assert.equal(model.edges.length, 0);
});

test('AcciMap supports the documented maximum of twelve named levels', () => {
  const model = make();
  model.options.levels = Array.from({ length: 12 }, (_, index) => `Level ${index + 1}`);
  model.nodes[0].attributes.level = 12;
  assert.deepEqual(analyseAccimap(model), {});
});

const invalid = [
  ['missing levels', model => { delete model.options.levels; }, /named levels/],
  ['a level count instead of names', model => { model.options.levels = 4; }, /named levels/],
  ['one level', model => { model.options.levels = ['Work']; }, /two to twelve/],
  ['thirteen levels', model => { model.options.levels = Array.from({ length: 13 }, (_, i) => `L${i}`); }, /two to twelve/],
  ['non-string level name', model => { model.options.levels = ['Policy', 2]; }, /non-empty strings/],
  ['empty level name', model => { model.options.levels = ['Policy', '  ']; }, /non-empty strings/],
  ['ambiguous duplicate level name', model => { model.options.levels = ['Work', ' Work ']; }, /unique/],
  ['missing placement', model => { delete model.nodes[0].attributes.level; }, /integer level/],
  ['string placement', model => { model.nodes[0].attributes.level = '1'; }, /integer level/],
  ['fractional placement', model => { model.nodes[0].attributes.level = 1.5; }, /integer level/],
  ['zero placement', model => { model.nodes[0].attributes.level = 0; }, /integer level/],
  ['placement outside profile', model => { model.nodes[0].attributes.level = 5; }, /integer level/],
  ['missing edge kind', model => { delete model.edges[0].attributes.kind; }, /explicit kind/],
  ['causality inferred from a support edge', model => { model.edges[0].attributes.kind = 'supports'; }, /explicit kind/],
  ['self relationship', model => { model.edges[0].to = model.edges[0].from; }, /distinct nodes/],
  ['unknown endpoint', model => { model.edges[0].to = 'missing'; }, /unknown endpoint/],
  ['unknown node category', model => { model.nodes[0].type = 'controller'; }, /node type/],
  ['unsupported numeric risk', model => { model.nodes[0].attributes.risk = 0.5; }, /unsupported attribute/],
  ['wrong diagram model', model => { model.kind = 'stamp'; }, /accimap model/],
];
for (const [name, change, message] of invalid) test(`AcciMap rejects ${name}`, () => {
  const model = make(); change(model);
  assert.throws(() => analyseAccimap(model), message);
});

test('actual Mermaid registers, detects and renders the AcciMap example with named level bands', async () => {
  const example = await readFile(new URL('../examples/accimap.mmd', import.meta.url), 'utf8');
  const dom = new JSDOM('<!doctype html><html><body></body></html>');
  globalThis.window = dom.window; globalThis.document = dom.window.document;
  globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
  const { default: mermaid } = await import('mermaid');
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict' });
  await mermaid.registerExternalDiagrams([accimap]);
  assert.equal((await mermaid.parse(example)).diagramType, 'rcagent-accimap');
  const { svg } = await mermaid.render('accimap-fixture', example);
  const doc = new JSDOM(svg, { contentType: 'image/svg+xml' }).window.document;
  assert.equal(doc.querySelectorAll('[data-level]').length, 4);
  assert.equal(doc.querySelectorAll('[data-node-id]').length, 5);
  assert.equal(doc.querySelectorAll('[data-edge-id]').length, 3);
  assert.match(doc.documentElement.textContent, /No declared factors or events at this level/);
  assert.match(doc.documentElement.textContent, /counterevidence/);
  assert.match(doc.documentElement.textContent, /layout does not establish causation/);
  assert.equal(doc.querySelectorAll('script,foreignObject,image,a').length, 0);
});
