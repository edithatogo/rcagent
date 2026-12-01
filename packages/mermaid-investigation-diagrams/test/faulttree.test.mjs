import assert from 'node:assert/strict';
import test from 'node:test';
import { validateFaulttree as analyseSpecialist } from '../dist/semantics/faulttree.js';
import { emptyModel } from '../dist/model.js';

const node = (id, type, attributes = {}) => ({ id, type, label: id, attributes });
const edge = (id, from, to, attributes = {}) => ({ id, from, to, label: id, attributes });
const graph = (kind, nodes, edges, options = {}) =>
  ({ ...emptyModel(kind), nodes, edges, options });

function faultTree() {
  return graph('faulttree', [node('top', 'top'), node('gate', 'and'),
    node('a', 'basic'), node('b', 'undeveloped')],
  [edge('d', 'top', 'gate'), edge('a1', 'gate', 'a'), edge('b1', 'gate', 'b')]);
}

test('FTA validates typed Boolean structure without inferring probability', () => {
  const model = faultTree();
  const before = structuredClone(model);
  assert.deepEqual(analyseSpecialist(model), {});
  assert.deepEqual(model, before);
  model.nodes[1].type = 'or';
  model.nodes[2].attributes.probability = null;
  assert.deepEqual(analyseSpecialist(model), {});
});

test('FTA rejects a reachable cycle instead of rendering recursive fault logic', () => {
  const model = graph('faulttree', [node('top', 'top'), node('g', 'or'),
    node('a', 'intermediate'), node('ga', 'or'), node('b', 'basic')], [
    edge('1', 'top', 'g'), edge('2', 'g', 'a'), edge('3', 'g', 'b'),
    edge('4', 'a', 'ga'), edge('5', 'ga', 'a'), edge('6', 'ga', 'b')]);
  assert.throws(() => analyseSpecialist(model), /cycle/);
});

test('FTA supports a shared basic event identity in a DAG', () => {
  const model = graph('faulttree', [node('top', 'top'), node('g', 'or'),
    node('ab', 'intermediate'), node('ac', 'intermediate'),
    node('gab', 'and'), node('gac', 'and'), node('a', 'basic'),
    node('b', 'basic'), node('c', 'basic')], [
    edge('1', 'top', 'g'), edge('2', 'g', 'ab'), edge('3', 'g', 'ac'),
    edge('4', 'ab', 'gab'), edge('5', 'ac', 'gac'), edge('6', 'gab', 'a'),
    edge('7', 'gab', 'b'), edge('8', 'gac', 'a'), edge('9', 'gac', 'c')]);
  assert.deepEqual(analyseSpecialist(model), {});
});

for (const [name, change, message] of [
  ['multiple tops', m => { m.nodes[2].type = 'top'; }, /one top/],
  ['unsupported gate', m => { m.nodes[1].type = 'PAND'; }, /unsupported node type/],
  ['unary gate', m => { m.edges.pop(); m.nodes.pop(); }, /two distinct/],
  ['leaf children', m => { m.edges.push(edge('x', 'a', 'b')); }, /leaf|decomposition/],
  ['event to event', m => { m.edges[0].to = 'a'; }, /gate/],
  ['gate to gate', m => { m.edges[1].to = 'gate'; }, /event|cycle/],
  ['unreachable event', m => { m.nodes.push(node('x', 'basic')); }, /reachable/],
  ['numerical probability', m => { m.nodes[2].attributes.probability = .1; }, /quantification/],
  ['numerical edge probability', m => { m.edges[0].attributes.probability = .1; }, /quantification/],
  ['duplicate gate inputs', m => { m.edges[2].to = 'a'; }, /two distinct/],
  ['multiple gate owners', m => { m.edges.push(edge('x', 'b', 'gate')); }, /owning event|leaf/],
  ['incoming top edge', m => { m.edges.push(edge('x', 'a', 'top')); }, /incoming/],
  ['empty tree', m => { m.nodes = []; m.edges = []; }, /requires nodes/],
]) {
  test(`FTA rejects ${name}`, () => {
    const model = faultTree(); change(model);
    assert.throws(() => analyseSpecialist(model), message);
  });
}

for (const [name, change, message] of [
  ['duplicate node', m => { m.nodes.push(m.nodes[0]); }, /duplicate node/],
  ['duplicate edge', m => { m.edges.push(m.edges[0]); }, /duplicate edge/],
  ['dangling endpoint', m => { m.edges[0].to = 'missing'; }, /unknown endpoint/],
  ['unrelated loop data', m => { m.loops = [{ id: 'x', edges: [] }]; }, /loop declarations/],
  ['unrelated chart data', m => { m.series = { name: 'x', values: [1, 2] }; }, /series/],
]) test(`specialists reject ${name}`, () => {
  const model = faultTree(); change(model);
  assert.throws(() => analyseSpecialist(model), message);
});
