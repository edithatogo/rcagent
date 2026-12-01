import assert from 'node:assert/strict';
import test from 'node:test';
import { validateXmrchart as analyseSpecialist } from '../dist/semantics/xmrchart.js';
import { emptyModel } from '../dist/model.js';

const node = (id, type, attributes = {}) => ({ id, type, label: id, attributes });
const edge = (id, from, to, attributes = {}) => ({ id, from, to, label: id, attributes });
const graph = (kind, nodes, edges, options = {}) =>
  ({ ...emptyModel(kind), nodes, edges, options });
const approx = (actual, expected) => assert.ok(Math.abs(actual - expected) < 1e-12);

function xmr(values = [10, 12, 11, 13, 12, 20], baseline = 5) {
  return { ...emptyModel('xmrchart'), series: { name: 'Synthetic measurements', values }, baseline,
    options: { measure: 'individual', units: 'synthetic units', baselineStable: false,
      denominator: 'none', rule: 'three_sigma' } };
}

test('XmR frozen baseline agrees with the independent rational oracle', () => {
  const model = xmr(); const before = structuredClone(model);
  const result = analyseSpecialist(model).xmr;
  assert.equal(result.mean, 11.6); assert.equal(result.meanMovingRange, 1.5);
  assert.deepEqual(result.movingRanges, [null, 2, 1, 2, 1, 8]);
  approx(result.lowerLimit, 7.610638297872341); approx(result.upperLimit, 15.58936170212766);
  approx(result.movingRangeUpperLimit, 4.9005);
  assert.deepEqual(result.individualSignals, [5]); assert.deepEqual(result.movingRangeSignals, [5]);
  assert.equal(result.baseline, 5); assert.equal(result.degenerate, false);
  assert.deepEqual(model, before);
});

test('XmR ten-point regression has zero three-sigma breaches and a negative LCL', () => {
  const result = analyseSpecialist(xmr([4.2, 3.8, 4.1, 8.9, 3.5, 3.9, 4, 3.7, 9.2, 3.8], 10)).xmr;
  approx(result.mean, 4.91); approx(result.meanMovingRange, 113 / 45);
  approx(result.lowerLimit, -1.7684869976359339); approx(result.upperLimit, 11.588486997635934);
  approx(result.movingRangeUpperLimit, 8.2038);
  assert.deepEqual(result.individualSignals, []); assert.deepEqual(result.movingRangeSignals, []);
});

test('XmR monitoring gaps never become zero or bridge a missing observation', () => {
  const result = analyseSpecialist(xmr([10, 12, 11, 13, 12, null, 20, 19], 5)).xmr;
  assert.deepEqual(result.movingRanges, [null, 2, 1, 2, 1, null, null, 1]);
  assert.deepEqual(result.individualSignals, [6, 7]); assert.deepEqual(result.movingRangeSignals, []);
});

test('XmR zero variability is explicit and supplies no inferred signals', () => {
  const result = analyseSpecialist(xmr([5, 5, 5, 9], 3)).xmr;
  assert.equal(result.degenerate, true); assert.equal(result.lowerLimit, 5);
  assert.equal(result.upperLimit, 5); assert.deepEqual(result.individualSignals, []);
});

for (const [name, change, message] of [
  ['baseline missingness', m => { m.series.values[2] = null; }, /baseline.*missing/],
  ['fractional baseline', m => { m.baseline = 2.5; }, /baseline/],
  ['short baseline', m => { m.baseline = 1; }, /baseline/],
  ['out-of-range baseline', m => { m.baseline = 20; }, /baseline/],
  ['nonfinite value', m => { m.series.values[2] = NaN; }, /finite/],
  ['boolean value', m => { m.series.values[2] = true; }, /finite/],
  ['no series', m => { m.series = null; }, /series/],
  ['variable denominator', m => { m.options.denominator = 'varying'; }, /denominator/],
  ['unspecified stability', m => { delete m.options.baselineStable; }, /baselineStable/],
  ['unknown rule', m => { m.options.rule = 'all_rules'; }, /rule/],
  ['rate measure', m => { m.options.measure = 'rate'; }, /measure/],
  ['no units', m => { m.options.units = ''; }, /units/],
  ['graph overlay', m => { m.nodes.push(node('a', 'variable')); }, /graph/],
  ['numeric overflow', m => { m.series.values = [1e308, -1e308]; m.baseline = 2; }, /overflow/],
  ['baseline sum overflow', m => { m.series.values = [1e308, 1e308]; m.baseline = 2; }, /overflow/],
]) test(`XmR rejects ${name}`, () => {
  const model = xmr(); change(model);
  assert.throws(() => analyseSpecialist(model), message);
});

test('XmR accepts explicit fixed-denominator and stable-baseline declarations without changing arithmetic', () => {
  const model = xmr();
  model.options.denominator = 'fixed';
  model.options.baselineStable = true;
  assert.equal(analyseSpecialist(model).xmr.mean, 11.6);
});

