import assert from 'node:assert/strict';
import test from 'node:test';
import { validateCausalloop as analyseSpecialist } from '../dist/semantics/causalloop.js';
import { emptyModel } from '../dist/model.js';

const node = (id, type, attributes = {}) => ({ id, type, label: id, attributes });
const edge = (id, from, to, attributes = {}) => ({ id, from, to, label: id, attributes });
const graph = (kind, nodes, edges, options = {}) =>
  ({ ...emptyModel(kind), nodes, edges, options });
const approx = (actual, expected) => assert.ok(Math.abs(actual - expected) < 1e-12);

function causalLoop(signs) {
  const model = graph('causalloop', ['a', 'b', 'c'].map(id => node(id, 'variable')), [
    edge('ab', 'a', 'b', { sign: signs[0], delay: true }),
    edge('bc', 'b', 'c', { sign: signs[1], delay: 'duration unknown' }),
    edge('ca', 'c', 'a', { sign: signs[2] })]);
  model.loops = [{ id: 'loop', edges: ['ab', 'bc', 'ca'] }];
  return model;
}

for (const [signs, polarity] of [
  [['+', '+', '+'], 'reinforcing'], [['+', '-', '+'], 'balancing'],
  [['-', '-', '+'], 'reinforcing'], [['+', '?', '-'], 'unknown']
]) test(`CLD ${signs.join('')} has ${polarity} structural polarity`, () => {
  assert.equal(analyseSpecialist(causalLoop(signs)).loops.loop, polarity);
});

for (const [name, change, message] of [
  ['open path', m => { m.loops[0].edges.pop(); }, /closed/],
  ['disconnected order', m => { m.loops[0].edges = ['ab', 'ca', 'bc']; }, /continuous/],
  ['repeated edge', m => { m.loops[0].edges = ['ab', 'bc', 'ca', 'ab']; }, /repeat/],
  ['missing edge', m => { m.loops[0].edges = ['ab', 'bc', 'missing']; }, /unknown edge/],
  ['invalid sign', m => { m.edges[0].attributes.sign = 'positive'; }, /sign/],
  ['invalid delay', m => { m.edges[0].attributes.delay = 3; }, /delay/],
  ['invalid version', m => { m.nodes[0].attributes.version = 2; }, /version/],
  ['wrong node type', m => { m.nodes[0].type = 'factor'; }, /variable/],
  ['duplicate loop', m => { m.loops.push(m.loops[0]); }, /duplicate loop/],
  ['empty loop', m => { m.loops[0].edges = []; }, /closed path/],
]) test(`CLD rejects ${name}`, () => {
  const model = causalLoop(['+', '+', '+']); change(model);
  assert.throws(() => analyseSpecialist(model), message);
});

test('CLD preserves explicit absence of delay and variable version without mutating input', () => {
  const model = causalLoop(['+', '+', '+']);
  model.edges[0].attributes.delay = false;
  model.nodes[0].attributes.version = 'synthetic-v1';
  const before = structuredClone(model);
  assert.equal(analyseSpecialist(model).loops.loop, 'reinforcing');
  assert.deepEqual(model, before);
});

test('CLD rejects a figure-eight walk masquerading as one simple loop', () => {
  const model = causalLoop(['+', '+', '+']);
  model.nodes.push(node('d', 'variable'));
  model.edges.push(edge('ad', 'a', 'd', { sign: '+' }), edge('da', 'd', 'a', { sign: '+' }));
  model.loops[0].edges.push('ad', 'da');
  assert.throws(() => analyseSpecialist(model), /simple cycle/);
});

