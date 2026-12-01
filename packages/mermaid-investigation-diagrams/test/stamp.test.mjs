import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { JSDOM } from 'jsdom';
import { parseDiagram } from '../dist/parser.js';
import { analyseStamp, stamp } from '../dist/stamp.js';

const source = `stamp-beta
option mode=STPA
node controller controller "Routing controller"
node process process "Route notification"
node constraint constraint "Confirm the route before the review point"
node action unsafe_action "Confirmation not issued" UCAcategory=not_provided context="When the alternate route is needed" status=hypothesis source="synthetic-H1"
edge control controller -> process "Route notification" kind=control
edge feedback process -> controller "Receipt feedback absent in this scenario" kind=feedback status=absent
edge rule constraint -> controller "Declared responsibility" kind=constraint
edge owner controller -> action "Source controller" kind=unsafe_action
edge target action -> process "Controlled process" kind=unsafe_action`;
const make = () => parseDiagram(source, 'stamp');

test('STAMP retains explicit control and absent feedback without inventing a successful loop', () => {
  const model = make(); const before = structuredClone(model);
  assert.deepEqual(analyseStamp(model), {});
  assert.deepEqual(model, before);
  assert.equal(model.edges.find(edge => edge.id === 'feedback').attributes.status, 'absent');
});

test('STAMP permits partial control structures without inferring undeclared actions or feedback', () => {
  const model = parseDiagram('stamp-beta\noption mode=STAMP\nnode c controller "Controller"\nnode p process "Process"');
  assert.deepEqual(analyseStamp(model), {});
  assert.equal(model.edges.length, 0);
});

test('STAMP permits controller hierarchies, feedback cycles and a constraint attached to an unsafe action', () => {
  const model = make();
  model.nodes.push({ id: 'supervisor', type: 'controller', label: 'Supervisory controller', attributes: {} });
  model.edges.push(
    { id: 'supervise', from: 'supervisor', to: 'controller', label: 'Supervisory action', attributes: { kind: 'control' } },
    { id: 'report', from: 'controller', to: 'supervisor', label: 'State report', attributes: { kind: 'feedback' } },
    { id: 'constrain_action', from: 'constraint', to: 'action', label: 'Declared constraint', attributes: { kind: 'constraint' } },
  );
  assert.deepEqual(analyseStamp(model), {});
});

for (const mode of ['STAMP', 'CAST']) test(`${mode} accepts a contextual action annotation without claiming a complete STPA UCA`, () => {
  const model = make(); model.options.mode = mode;
  delete model.nodes[3].attributes.UCAcategory;
  delete model.nodes[3].attributes.context;
  assert.deepEqual(analyseStamp(model), {});
});

for (const category of ['not_provided', 'provided', 'timing_order', 'duration']) test(`STPA accepts the ${category} UCA class`, () => {
  const model = make(); model.nodes[3].attributes.UCAcategory = category;
  assert.deepEqual(analyseStamp(model), {});
});

test('STAMP allows separate assertions with the same UCA source and several explicit controlled targets', () => {
  const model = make();
  model.edges.push({ id: 'owner2', from: 'controller', to: 'action', label: 'Alternative source account', attributes: { kind: 'unsafe_action', status: 'contested' } });
  model.nodes.push({ id: 'p2', type: 'process', label: 'Second controlled process', attributes: {} });
  model.edges.push({ id: 'target2', from: 'action', to: 'p2', label: 'Also applies to this process', attributes: { kind: 'unsafe_action' } });
  assert.deepEqual(analyseStamp(model), {});
});

const invalid = [
  ['missing mode', model => { delete model.options.mode; }, /mode=STAMP, CAST or STPA/],
  ['unknown mode', model => { model.options.mode = 'RCA'; }, /mode=STAMP, CAST or STPA/],
  ['non-string mode', model => { model.options.mode = ['STPA']; }, /mode=STAMP, CAST or STPA/],
  ['no controller', model => { model.nodes[0].type = 'process'; }, /controller and a controlled process/],
  ['no process', model => { model.nodes[1].type = 'controller'; }, /controller and a controlled process/],
  ['missing STPA category', model => { delete model.nodes[3].attributes.UCAcategory; }, /requires UCAcategory/],
  ['unknown UCA class', model => { model.nodes[3].attributes.UCAcategory = 'human_error'; }, /UCAcategory/],
  ['non-string UCA class', model => { model.nodes[3].attributes.UCAcategory = 1; }, /UCAcategory/],
  ['missing STPA context', model => { delete model.nodes[3].attributes.context; }, /requires.*context/],
  ['blank UCA context', model => { model.nodes[3].attributes.context = ' '; }, /non-empty context/],
  ['non-string UCA context', model => { model.nodes[3].attributes.context = true; }, /non-empty context/],
  ['UCA fields on a controller', model => { model.nodes[0].attributes.context = 'Some state'; }, /only unsafe_action/],
  ['missing edge kind', model => { delete model.edges[0].attributes.kind; }, /explicit kind/],
  ['unsupported causal edge', model => { model.edges[0].attributes.kind = 'causes'; }, /explicit kind/],
  ['reversed control edge', model => { model.edges[0].from = 'process'; model.edges[0].to = 'controller'; }, /control edge/],
  ['reversed feedback edge', model => { model.edges[1].from = 'controller'; model.edges[1].to = 'process'; }, /feedback edge/],
  ['constraint treated as a controller', model => { model.edges[2].attributes.kind = 'control'; }, /control edge/],
  ['reversed constraint attachment', model => { model.edges[2].from = 'controller'; model.edges[2].to = 'constraint'; }, /constraint edge/],
  ['unsafe action with wrong source type', model => { model.edges[3].from = 'process'; }, /unsafe_action edge/],
  ['unsafe action with wrong target type', model => { model.edges[4].to = 'constraint'; }, /unsafe_action edge/],
  ['unattached constraint', model => { model.edges = model.edges.filter(edge => edge.id !== 'rule'); }, /constraint.*target/],
  ['UCA without a controller', model => { model.edges = model.edges.filter(edge => edge.id !== 'owner'); }, /one source controller/],
  ['UCA without a target', model => { model.edges = model.edges.filter(edge => edge.id !== 'target'); }, /controlled target/],
  ['ambiguous UCA ownership', model => {
    model.nodes.push({ id: 'other', type: 'controller', label: 'Another controller', attributes: {} });
    model.edges.push({ id: 'owner2', from: 'other', to: 'action', label: 'Another source', attributes: { kind: 'unsafe_action' } });
  }, /one source controller/],
  ['self control', model => { model.edges[0].to = 'controller'; }, /distinct nodes/],
  ['wrong diagram model', model => { model.kind = 'seips'; }, /stamp model/],
];
for (const [name, change, message] of invalid) test(`STAMP rejects ${name}`, () => {
  const model = make(); change(model);
  assert.throws(() => analyseStamp(model), message);
});

test('actual Mermaid renders typed STAMP relationships and preserves the missing-feedback statement', async () => {
  const example = await readFile(new URL('../examples/stamp.mmd', import.meta.url), 'utf8');
  const dom = new JSDOM('<!doctype html><html><body></body></html>');
  globalThis.window = dom.window; globalThis.document = dom.window.document;
  globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
  const { default: mermaid } = await import('mermaid');
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict' });
  await mermaid.registerExternalDiagrams([stamp]);
  assert.equal((await mermaid.parse(example)).diagramType, 'rcagent-stamp');
  const { svg } = await mermaid.render('stamp-fixture', example);
  const doc = new JSDOM(svg, { contentType: 'image/svg+xml' }).window.document;
  assert.equal(doc.querySelectorAll('[data-node-id]').length, 4);
  assert.equal(doc.querySelectorAll('[data-edge-id]').length, 5);
  const feedback = doc.querySelector('[data-control-kind="feedback"]');
  assert.ok(feedback.querySelector('path[stroke-dasharray]'));
  assert.match(feedback.textContent, /absent/);
  assert.match(doc.documentElement.textContent, /UCAcategory/);
  assert.match(doc.documentElement.textContent, /When the alternate route is needed/);
  assert.equal(doc.querySelectorAll('script,foreignObject,image,a').length, 0);
});
