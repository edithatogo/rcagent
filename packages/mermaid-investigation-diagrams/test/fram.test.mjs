import assert from 'node:assert/strict';
import test from 'node:test';
import { validateFram as analyseSpecialist } from '../dist/semantics/fram.js';
import { emptyModel } from '../dist/model.js';

const node = (id, type, attributes = {}) => ({ id, type, label: id, attributes });
const edge = (id, from, to, attributes = {}) => ({ id, from, to, label: id, attributes });
const graph = (kind, nodes, edges, options = {}) =>
  ({ ...emptyModel(kind), nodes, edges, options });
const approx = (actual, expected) => assert.ok(Math.abs(actual - expected) < 1e-12);

const aspects = () => ({ input: 'Input', output: 'Output', precondition: 'unknown',
  resource: 'unknown', control: 'unknown', time: 'unknown', variability: 'timing unknown' });
function fram() {
  return graph('fram', ['a', 'b', 'c'].map(id => node(id, 'function', aspects())), [
    edge('ab', 'a', 'b', { fromAspect: 'O', toAspect: 'I' }),
    edge('ac', 'a', 'c', { fromAspect: 'O', toAspect: 'R' }),
    edge('bc', 'b', 'c', { fromAspect: 'O', toAspect: 'C' })]);
}

test('FRAM validates aspect endpoints and permits cyclic functional dependencies', () => {
  const model = fram(); model.edges.push(edge('ca', 'c', 'a', { fromAspect: 'O', toAspect: 'P' }));
  const before = structuredClone(model);
  assert.deepEqual(analyseSpecialist(model), {}); assert.deepEqual(model, before);
  model.edges[3].attributes.toAspect = 'T';
  assert.deepEqual(analyseSpecialist(model), {});
});

test('FRAM preserves explicitly unfilled ports for source and sink boundary functions', () => {
  const model = graph('fram', [
    node('source', 'function', { ...aspects(), input: 'unknown', role: 'background_source' }),
    node('sink', 'function', { ...aspects(), output: 'unknown', role: 'background_sink' })
  ], [edge('coupling', 'source', 'sink', { fromAspect: 'O', toAspect: 'I' })]);
  assert.deepEqual(analyseSpecialist(model), {});
});

for (const [name, change, message] of [
  ['missing port', m => { delete m.nodes[0].attributes.time; }, /time/],
  ['nontext port', m => { m.nodes[0].attributes.time = 10; }, /time/],
  ['Output to Output', m => { m.edges[0].attributes.toAspect = 'O'; }, /receiving aspect/],
  ['Input as source', m => { m.edges[0].attributes.fromAspect = 'I'; }, /Output/],
  ['edge variability', m => { m.edges[0].attributes.variability = 'late'; }, /variability/],
  ['invalid variability', m => { m.nodes[0].attributes.variability = true; }, /variability/],
  ['invalid role', m => { m.nodes[0].attributes.role = 'unknown'; }, /role/],
  ['null role', m => { m.nodes[0].attributes.role = null; }, /role/],
  ['source has defined input', m => { m.nodes[0].attributes.role = 'background_source'; }, /background_source/],
  ['sink has defined output', m => { m.nodes[0].attributes.role = 'background_sink'; }, /background_sink/],
  ['wrong node type', m => { m.nodes[0].type = 'factor'; }, /function/],
]) test(`FRAM rejects ${name}`, () => {
  const model = fram(); change(model);
  assert.throws(() => analyseSpecialist(model), message);
});

