import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { JSDOM } from 'jsdom';
import { parseDiagram } from '../dist/parser.js';
import { analyseSwisscheese, swisscheese } from '../dist/swisscheese.js';

const source = `swisscheese-beta
node a layer "Route check" order=1 gap=0.2 status=failed
node b layer "Receipt check" order=2 gap=0.7 status=failed
node c layer "Review check" order=3 status=unknown
node d layer "Alternative channel" order=4 status=effective
edge s1 a -> b "Declared sequence" kind=sequence
edge s2 b -> c "Declared sequence" kind=sequence
edge s3 c -> d "Declared sequence" kind=sequence
edge t1 a -> b "Supplied failure trajectory" kind=trajectory status=observed
edge t2 b -> c "Possible continuation" kind=trajectory status=hypothesis`;
const make = () => parseDiagram(source, 'swisscheese');

test('Swiss Cheese preserves supplied layer states and distinguishes ordering from a failure trajectory', () => {
  const model = make(); const before = structuredClone(model);
  assert.deepEqual(analyseSwisscheese(model), {});
  assert.deepEqual(model, before);
  assert.equal(model.nodes[2].attributes.gap, undefined);
  assert.equal(model.nodes[3].attributes.status, 'effective');
});

test('Swiss Cheese accepts arbitrary positive unique order values without changing source order', () => {
  const model = make();
  [1, 10, 20, Number.MAX_SAFE_INTEGER].forEach((order, index) => { model.nodes[index].attributes.order = order; });
  model.nodes.reverse(); const before = structuredClone(model);
  assert.deepEqual(analyseSwisscheese(model), {});
  assert.deepEqual(model, before);
});

test('Swiss Cheese gap endpoints 0 and 1 are display positions, while null stays unknown', () => {
  const model = make();
  model.nodes[0].attributes.gap = 0; model.nodes[1].attributes.gap = 1;
  model.nodes[2].attributes.gap = null;
  assert.deepEqual(analyseSwisscheese(model), {});
  assert.equal(model.nodes[2].attributes.gap, null);
});

test('Swiss Cheese allows supplied failure status with unknown gap geometry', () => {
  const model = make(); delete model.nodes[0].attributes.gap; delete model.nodes[1].attributes.gap;
  assert.deepEqual(analyseSwisscheese(model), {});
});

for (const status of ['hypothesis', 'unknown', 'unassessed', 'contested']) test(`Swiss Cheese retains an explicitly ${status} possible trajectory through unassessed layers`, () => {
  const model = make(); model.nodes[2].attributes.status = 'unassessed'; model.edges[4].attributes.status = status;
  assert.deepEqual(analyseSwisscheese(model), {});
});

test('Swiss Cheese sequencing can include effective layers and does not manufacture a trajectory', () => {
  const model = make(); model.edges = model.edges.filter(edge => edge.attributes.kind === 'sequence');
  model.nodes.forEach(node => { node.attributes.status = 'effective'; });
  assert.deepEqual(analyseSwisscheese(model), {});
  assert.equal(model.edges.length, 3);
});

test('Swiss Cheese permits an explicitly unknown partial layer inventory without relations', () => {
  const model = parseDiagram('swisscheese-beta\nnode layer layer "Unassessed safeguard" order=1 status=unknown');
  assert.deepEqual(analyseSwisscheese(model), {});
  assert.equal(model.edges.length, 0);
});

const invalid = [
  ['missing order', model => { delete model.nodes[0].attributes.order; }, /positive safe-integer order/],
  ['string order', model => { model.nodes[0].attributes.order = '1'; }, /positive safe-integer order/],
  ['fractional order', model => { model.nodes[0].attributes.order = 1.5; }, /positive safe-integer order/],
  ['zero order', model => { model.nodes[0].attributes.order = 0; }, /positive safe-integer order/],
  ['negative order', model => { model.nodes[0].attributes.order = -1; }, /positive safe-integer order/],
  ['unsafe integer order', model => { model.nodes[0].attributes.order = Number.MAX_SAFE_INTEGER + 1; }, /positive safe-integer order/],
  ['duplicate order', model => { model.nodes[1].attributes.order = 1; }, /unique order/],
  ['missing layer status', model => { delete model.nodes[0].attributes.status; }, /status=unknown, failed, effective or unassessed/],
  ['unrecognized layer status', model => { model.nodes[0].attributes.status = 'probably_safe'; }, /status=unknown, failed, effective or unassessed/],
  ['string gap', model => { model.nodes[0].attributes.gap = '0.5'; }, /gap must be/],
  ['negative gap', model => { model.nodes[0].attributes.gap = -0.1; }, /gap must be/],
  ['gap above one', model => { model.nodes[0].attributes.gap = 1.1; }, /gap must be/],
  ['non-finite gap', model => { model.nodes[0].attributes.gap = Infinity; }, /invalid attribute/],
  ['missing edge kind', model => { delete model.edges[0].attributes.kind; }, /explicit kind/],
  ['unsupported progression kind', model => { model.edges[0].attributes.kind = 'causal'; }, /explicit kind/],
  ['backward sequence', model => { model.edges[0].from = 'b'; model.edges[0].to = 'a'; }, /advance in declared layer order/],
  ['self sequence', model => { model.edges[0].to = 'a'; }, /advance in declared layer order/],
  ['trajectory skipping a declared layer', model => { model.edges[3].to = 'c'; }, /adjacent declared layers/],
  ['trajectory skipping an effective intermediate layer', model => { model.nodes[2].attributes.status = 'effective'; model.edges[3].from = 'b'; model.edges[3].to = 'd'; }, /adjacent declared layers/],
  ['asserted trajectory through an effective target', model => { model.nodes[1].attributes.status = 'effective'; }, /effective layer/],
  ['hypothetical trajectory through an effective source', model => { model.nodes[1].attributes.status = 'effective'; model.edges = [model.edges[4]]; }, /effective layer/],
  ['unknown layer asserted to have failed', model => { model.edges[4].attributes.status = 'observed'; }, /explicit uncertain status/],
  ['unassessed layer asserted to have failed', model => { model.nodes[1].attributes.status = 'unassessed'; }, /explicit uncertain status/],
  ['missing uncertain trajectory status', model => { delete model.edges[4].attributes.status; }, /explicit uncertain status/],
  ['aligned holes substituted for failure evidence', model => { model.nodes[2].attributes.gap = 0.7; model.edges[4].attributes.status = 'observed'; }, /explicit uncertain status/],
  ['unsupported risk probability', model => { model.nodes[0].attributes.probability = 0.2; }, /unsupported attribute/],
  ['non-layer node', model => { model.nodes[0].type = 'cause'; }, /node type/],
  ['wrong diagram model', model => { model.kind = 'bowtie'; }, /swisscheese model/],
];
for (const [name, change, message] of invalid) test(`Swiss Cheese rejects ${name}`, () => {
  const model = make(); change(model);
  assert.throws(() => analyseSwisscheese(model), message);
});

test('actual Mermaid renders only supplied Swiss Cheese gaps and retains uncertain geometry', async () => {
  const example = await readFile(new URL('../examples/swisscheese.mmd', import.meta.url), 'utf8');
  const dom = new JSDOM('<!doctype html><html><body></body></html>');
  globalThis.window = dom.window; globalThis.document = dom.window.document;
  globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
  const { default: mermaid } = await import('mermaid');
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict' });
  await mermaid.registerExternalDiagrams([swisscheese]);
  assert.equal((await mermaid.parse(example)).diagramType, 'rcagent-swisscheese');
  const { svg } = await mermaid.render('swisscheese-fixture', example);
  const doc = new JSDOM(svg, { contentType: 'image/svg+xml' }).window.document;
  assert.equal(doc.querySelectorAll('[data-node-id]').length, 4);
  assert.equal(doc.querySelectorAll('[data-edge-id]').length, 5);
  assert.equal(doc.querySelectorAll('[data-gap-position]').length, 2);
  assert.equal(doc.querySelector('[data-node-id="c"]').hasAttribute('data-gap-position'), false);
  assert.match(doc.querySelector('[data-node-id="c"]').textContent, /Gap position: not supplied/);
  assert.match(doc.querySelector('[data-node-id="d"]').textContent, /effective/);
  const uncertain = doc.querySelector('[data-edge-id="t2"]');
  assert.equal(uncertain.getAttribute('data-gap-alignment'), 'unknown');
  assert.match([...uncertain.querySelectorAll('tspan')].map(span => span.textContent).join(' '), /gap alignment unknown/);
  assert.notEqual(doc.querySelector('[data-edge-id="s1"] path').getAttribute('d'),
    doc.querySelector('[data-edge-id="t1"] path').getAttribute('d'));
  assert.equal(doc.querySelectorAll('script,foreignObject,image,a').length, 0);
});
