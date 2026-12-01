import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { JSDOM } from 'jsdom';
import { parseDiagram } from '../dist/parser.js';
import { analyseSeips, seips } from '../dist/seips.js';

const source = `seips-beta
option mode=as_done
node person person "Declared operator"
node task task "Review notifications"
node tool tool "Notification terminal"
node organisation organisation "Work allocation"
node environment environment "Shared room"
node process process "Notification review process"
node outcome outcome "Observed review state" status=unknown
edge a person -> task "Performs task" kind=interaction
edge b tool -> task "Tool interaction" kind=interaction
edge c organisation -> process "Declared process arrangement" kind=process
edge d environment -> task "Work setting" kind=interaction
edge e task -> process "Part of review" kind=process
edge f process -> outcome "Recorded process-outcome relation" kind=outcome status=hypothesis
edge g outcome -> organisation "Review informs work design" kind=feedback`;
const comparison = `seips-beta
option mode=comparison
node pd person "Operator in observed work" view=as_done canonicalId=person1
node pi person "Operator in written plan" view=as_imagined canonicalId=person1
node td task "Observed review task" view=as_done
node ti task "Planned review task" view=as_imagined
edge done pd -> td "Observed task relationship" kind=interaction view=as_done
edge imagined pi -> ti "Planned task relationship" kind=interaction view=as_imagined
edge compare td -> ti "Compare task descriptions" kind=comparison`;
const make = () => parseDiagram(source, 'seips');
const compare = () => parseDiagram(comparison, 'seips');

test('SEIPS validates only supplied components and relations without changing causal status', () => {
  const model = make(); const before = structuredClone(model);
  assert.deepEqual(analyseSeips(model), {});
  assert.deepEqual(model, before);
  assert.equal(model.edges.find(edge => edge.id === 'f').attributes.status, 'hypothesis');
});

test('SEIPS keeps as-done and as-imagined descriptions distinct in a comparison', () => {
  const model = compare(); const before = structuredClone(model);
  assert.deepEqual(analyseSeips(model), {});
  assert.deepEqual(model, before);
  assert.equal(model.edges.length, 3);
});

test('SEIPS accepts an as-imagined view and optional matching view labels', () => {
  const model = make(); model.options.mode = 'as_imagined';
  model.nodes[0].attributes.view = 'as_imagined';
  model.edges[0].attributes.view = 'as_imagined';
  assert.deepEqual(analyseSeips(model), {});
});

test('SEIPS accepts a partial work-system inventory without fabricating missing categories', () => {
  const model = parseDiagram('seips-beta\noption mode=as_done\nnode p person "Participant"');
  assert.deepEqual(analyseSeips(model), {});
  assert.equal(model.nodes.length, 1);
  assert.equal(model.edges.length, 0);
});

test('SEIPS accepts explicit feedback cycles, process-process links and outcome interactions', () => {
  const model = make();
  model.nodes.push(
    { id: 'p2', type: 'process', label: 'Second process', attributes: {} },
    { id: 'o2', type: 'outcome', label: 'Second outcome', attributes: {} },
  );
  model.edges.push(
    { id: 'p_link', from: 'process', to: 'p2', label: 'Process relationship', attributes: { kind: 'process' } },
    { id: 'o_link', from: 'outcome', to: 'o2', label: 'Outcome relationship', attributes: { kind: 'outcome' } },
    { id: 'review', from: 'outcome', to: 'process', label: 'Process review', attributes: { kind: 'feedback' } },
  );
  assert.deepEqual(analyseSeips(model), {});
});

const invalid = [
  ['missing mode', make, model => { delete model.options.mode; }, /explicit mode/],
  ['unknown mode', make, model => { model.options.mode = 'SEIPS3'; }, /explicit mode/],
  ['non-string mode', make, model => { model.options.mode = ['as_done']; }, /explicit mode/],
  ['non-string node view', make, model => { model.nodes[0].attributes.view = true; }, /view=as_done or as_imagined/],
  ['mismatched single-view node', make, model => { model.nodes[0].attributes.view = 'as_imagined'; }, /match mode/],
  ['missing comparison node view', compare, model => { delete model.nodes[0].attributes.view; }, /requires.*view/],
  ['comparison with only one view', compare, model => { for (const node of model.nodes) node.attributes.view = 'as_done'; }, /both.*views/],
  ['missing edge kind', make, model => { delete model.edges[0].attributes.kind; }, /explicit kind/],
  ['unrecognized causal claim', make, model => { model.edges[0].attributes.kind = 'causes'; }, /explicit kind/],
  ['non-string edge view', make, model => { model.edges[0].attributes.view = 1; }, /view=as_done or as_imagined/],
  ['wrong edge view', make, model => { model.edges[0].attributes.view = 'as_imagined'; }, /match.*view/],
  ['ordinary relation crossing views', compare, model => { model.edges[0].to = 'ti'; }, /crosses views/],
  ['comparison relation in single-view model', make, model => { model.edges[0].attributes.kind = 'comparison'; }, /comparison mode/],
  ['comparison within the same view', compare, model => { model.edges[2].to = 'pd'; }, /opposite views/],
  ['comparison of different categories', compare, model => { model.edges[2].to = 'pi'; }, /same component type/],
  ['single-view label on a comparison', compare, model => { model.edges[2].attributes.view = 'as_done'; }, /cannot have a single view/],
  ['wrong process target', make, model => { model.edges[2].to = 'person'; }, /process edge/],
  ['outcome mislabelled as process input', make, model => { model.edges[2].from = 'outcome'; }, /process edge/],
  ['wrong outcome target', make, model => { model.edges[5].to = 'task'; }, /outcome edge/],
  ['tool relationship called outcome flow', make, model => { model.edges[5].from = 'tool'; }, /outcome edge/],
  ['person called process feedback', make, model => { model.edges[6].from = 'person'; }, /feedback edge/],
  ['feedback to an outcome', make, model => { model.edges[6].to = 'outcome'; model.edges[6].from = 'process'; }, /feedback edge/],
  ['self interaction', make, model => { model.edges[0].to = 'person'; }, /distinct nodes/],
  ['unknown work-system type', make, model => { model.nodes[0].type = 'root_cause'; }, /node type/],
  ['unsupported causal weight', make, model => { model.edges[0].attributes.weight = 0.8; }, /unsupported attribute/],
  ['wrong diagram model', make, model => { model.kind = 'accimap'; }, /seips model/],
];
for (const [name, factory, change, message] of invalid) test(`SEIPS rejects ${name}`, () => {
  const model = factory(); change(model);
  assert.throws(() => analyseSeips(model), message);
});

test('actual Mermaid renders a SEIPS comparison without merging views or adding interactions', async () => {
  const example = await readFile(new URL('../examples/seips.mmd', import.meta.url), 'utf8');
  const dom = new JSDOM('<!doctype html><html><body></body></html>');
  globalThis.window = dom.window; globalThis.document = dom.window.document;
  globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
  const { default: mermaid } = await import('mermaid');
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict' });
  await mermaid.registerExternalDiagrams([seips]);
  assert.equal((await mermaid.parse(example)).diagramType, 'rcagent-seips');
  const { svg } = await mermaid.render('seips-fixture', example);
  const doc = new JSDOM(svg, { contentType: 'image/svg+xml' }).window.document;
  assert.equal(doc.querySelectorAll('[data-node-id]').length, 8);
  assert.equal(doc.querySelectorAll('[data-edge-id]').length, 7);
  const frames=[...doc.querySelectorAll('[data-region="work-system"]')];
  assert.equal(frames.length, 2);
  assert.deepEqual(frames.map(frame=>frame.getAttribute('data-view')).sort(),['as_done','as_imagined']);
  assert.match(doc.querySelector('[data-node-id="person_done"]').textContent, /as_done/);
  assert.match(doc.querySelector('[data-node-id="person_plan"]').textContent, /as_imagined/);
  const visibleText=[...doc.querySelectorAll('text')].map(node=>node.textContent).join(' ');
  assert.match(visibleText, /do not establish causal contribution/);
  assert.equal(doc.querySelectorAll('script,foreignObject,image,a').length, 0);
});
