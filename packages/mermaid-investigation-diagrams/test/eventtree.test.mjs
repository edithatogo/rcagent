import assert from 'node:assert/strict';
import test from 'node:test';
import { validateEventtree as analyseSpecialist } from '../dist/semantics/eventtree.js';
import { emptyModel } from '../dist/model.js';

const node = (id, type, attributes = {}) => ({ id, type, label: id, attributes });
const edge = (id, from, to, attributes = {}) => ({ id, from, to, label: id, attributes });
const graph = (kind, nodes, edges, options = {}) =>
  ({ ...emptyModel(kind), nodes, edges, options });
const approx = (actual, expected) => assert.ok(Math.abs(actual - expected) < 1e-12);

function eventTree() {
  return graph('eventtree', [node('i', 'initiating'),
    node('a', 'branch', { stage: 1, exhaustive: true }),
    node('bs', 'branch', { stage: 2, exhaustive: true }),
    node('bf', 'branch', { stage: 2, exhaustive: true }),
    ...['ss', 'sf', 'fs', 'ff'].map(id => node(id, 'outcome'))], [
    edge('start', 'i', 'a', { probability: 1 }),
    edge('as', 'a', 'bs', { probability: .8 }), edge('af', 'a', 'bf', { probability: .2 }),
    edge('bss', 'bs', 'ss', { probability: .9 }), edge('bsf', 'bs', 'sf', { probability: .1 }),
    edge('bfs', 'bf', 'fs', { probability: .4 }), edge('bff', 'bf', 'ff', { probability: .6 })
  ], { stages: ['A', 'B'] });
}

test('ETA probabilities condition on each full history, never a shared stage', () => {
  const model = eventTree(); const before = structuredClone(model);
  const { pathProbabilities: p } = analyseSpecialist(model);
  approx(p.ss, .72); approx(p.sf, .08); approx(p.fs, .08); approx(p.ff, .12);
  approx(p.ss + p.sf + p.fs + p.ff, 1);
  assert.equal(p.i, 1); assert.equal(p.a, 1);
  assert.deepEqual(model, before);
});

test('ETA retains unknown conditional probabilities without inventing complements', () => {
  const model = eventTree();
  model.edges[1].attributes.probability = null;
  model.edges[2].attributes.probability = null;
  const { pathProbabilities: p } = analyseSpecialist(model);
  for (const id of ['bs', 'bf', 'ss', 'sf', 'fs', 'ff']) assert.equal(p[id], null);
});

test('ETA validates supplied conditional count ratios', () => {
  const model = eventTree();
  model.edges[1].attributes = { probability: .8, numerator: 8, denominator: 10 };
  approx(analyseSpecialist(model).pathProbabilities.ss, .72);
  model.edges[1].attributes.numerator = 7;
  assert.throws(() => analyseSpecialist(model), /count ratio/);
});

test('ETA requires explicit skipped stages for early outcomes', () => {
  const model = graph('eventtree', [node('i', 'initiating'),
    node('a', 'branch', { stage: 1, exhaustive: true }),
    node('s', 'outcome'), node('f', 'outcome')], [
    edge('start', 'i', 'a', { probability: 1 }),
    edge('s1', 'a', 's', { probability: .8, skips: [2] }),
    edge('f1', 'a', 'f', { probability: .2, skips: [2] })], { stages: ['A', 'B'] });
  approx(analyseSpecialist(model).pathProbabilities.s, .8);
  delete model.edges[1].attributes.skips;
  assert.throws(() => analyseSpecialist(model), /skipped stages/);
});

for (const [name, change, message] of [
  ['non-exhaustive known probabilities', m => { m.nodes[1].attributes.exhaustive = false; }, /exhaustive/],
  ['invalid sums', m => { m.edges[2].attributes.probability = .3; }, /sum/],
  ['negative probability', m => { m.edges[2].attributes.probability = -.2; }, /probability/],
  ['missing probability', m => { delete m.edges[2].attributes.probability; }, /probability/],
  ['nonfinite probability', m => { m.edges[2].attributes.probability = Infinity; }, /probability/],
  ['wrong count shape', m => { m.edges[1].attributes.denominator = 10; }, /counts/],
  ['zero denominator', m => { m.edges[1].attributes.numerator = 0; m.edges[1].attributes.denominator = 0; }, /counts/],
  ['stage inversion', m => { m.nodes[2].attributes.stage = 1; }, /stage/],
  ['unknown stage', m => { m.nodes[2].attributes.stage = 3; }, /stage/],
  ['history merge', m => { m.edges[2].to = 'bs'; }, /history|incoming/],
  ['extra root branch', m => { m.edges.push(edge('extra', 'i', 'ss', { probability: 1 })); }, /root|incoming/],
  ['root uncertainty', m => { m.edges[0].attributes.probability = .9; }, /root/],
  ['duplicate outcome label', m => { m.edges[2].label = m.edges[1].label; }, /labels/],
  ['non-integer skips', m => { m.edges[1].attributes.skips = [1.5]; }, /skipped stages/],
  ['missing stage declaration', m => { m.options.stages = []; }, /stages/],
  ['duplicate stages', m => { m.options.stages = ['A', 'A']; }, /stages/],
  ['unknown node kind', m => { m.nodes[2].type = 'gate'; }, /unsupported node/],
  ['missing root', m => { m.nodes[0].type = 'branch'; }, /initiating root/],
  ['root stage contradiction', m => { m.nodes[0].attributes.stage = 2; }, /root.*stage/],
  ['outcome stage', m => { m.nodes[4].attributes.stage = 2; }, /outcome.*stage/],
  ['untyped exhaustiveness', m => { m.nodes[1].attributes.exhaustive = 'true'; }, /exhaustive/],
  ['null skip list', m => { m.edges[1].attributes.skips = null; }, /skipped stages/],
  ['empty outcome label', m => { m.edges[1].label = ''; }, /labels/],
  ['outcome child', m => { m.edges.push(edge('extra', 'ss', 'sf', { probability: 1 })); }, /incoming|outcome/],
]) {
  test(`ETA rejects ${name}`, () => {
    const model = eventTree(); change(model);
    assert.throws(() => analyseSpecialist(model), message);
  });
}

test('ETA rejects underflow instead of inventing a zero-probability path', () => {
  const model = eventTree();
  model.edges[1].attributes.probability = 1e-200;
  model.edges[2].attributes.probability = 1;
  model.edges[3].attributes.probability = 1e-200;
  model.edges[4].attributes.probability = 1;
  assert.throws(() => analyseSpecialist(model), /underflow/);
});

test('ETA permits unquantified, explicitly non-exhaustive branch outcomes', () => {
  const model = eventTree();
  model.nodes[1].attributes.exhaustive = false;
  model.edges[1].attributes.probability = null;
  model.edges[2].attributes.probability = null;
  assert.equal(analyseSpecialist(model).pathProbabilities.ss, null);
});

