import type { DiagramAnalysis, DiagramModel } from '../model.js';
import { nonemptyText } from './common.js';

/** NIST n=2 individuals/range arithmetic over an explicitly frozen baseline. */
export function validateXmrchart(model: DiagramModel): DiagramAnalysis {
  if (model.nodes.length || model.edges.length || model.loops.length) {
    throw new Error('xmrchart does not accept graph nodes, edges or loops');
  }
  const { series, baseline, options } = model;
  if (!series || !Array.isArray(series.values) || !nonemptyText(series.name)) {
    throw new Error('xmrchart requires one named series');
  }
  if (typeof baseline !== 'number' || !Number.isSafeInteger(baseline) ||
    baseline < 2 || baseline > series.values.length) {
    throw new Error('xmrchart baseline must identify at least two initial observations within the series');
  }
  if (options.measure !== 'individual') throw new Error('xmrchart measure must be individual');
  if (!nonemptyText(options.units)) throw new Error('xmrchart units must be non-empty text');
  if (typeof options.baselineStable !== 'boolean') {
    throw new Error('xmrchart baselineStable must be an explicit boolean declaration');
  }
  if (options.denominator !== 'none' && options.denominator !== 'fixed') {
    throw new Error('xmrchart denominator must be none or fixed; varying exposure requires chart-family review');
  }
  if (options.rule !== 'three_sigma') throw new Error('xmrchart rule must be three_sigma');
  for (const value of series.values) {
    if (value !== null && (typeof value !== 'number' || !Number.isFinite(value))) {
      throw new Error('xmrchart observations must be finite numbers or null gaps');
    }
  }
  const baselineValues: number[] = [];
  for (let i = 0; i < baseline; i += 1) {
    const value = series.values[i];
    if (value === null || value === undefined) {
      throw new Error('xmrchart baseline contains missing observations');
    }
    baselineValues.push(value);
  }
  // A null at either endpoint breaks a range: gaps are never bridged or imputed.
  const movingRanges = series.values.map((value, i) => {
    const previous = series.values[i - 1];
    if (value === null || previous === null || previous === undefined) return null;
    const range = Math.abs(value - previous);
    if (!Number.isFinite(range)) throw new Error('xmrchart moving-range calculation overflow');
    return range;
  });
  const baselineRanges = movingRanges.slice(1, baseline).filter(value => value !== null);
  const mean = baselineValues.reduce((total, value) => total + value, 0) / baseline;
  const meanMovingRange = baselineRanges.reduce((total, value) => total + value, 0) / (baseline - 1);
  const spread = 3 * meanMovingRange / 1.128;
  const lowerLimit = mean - spread;
  const upperLimit = mean + spread;
  const movingRangeUpperLimit = 3.267 * meanMovingRange;
  if (![mean, meanMovingRange, lowerLimit, upperLimit, movingRangeUpperLimit].every(Number.isFinite)) {
    throw new Error('xmrchart baseline calculation overflow');
  }
  const degenerate = meanMovingRange === 0;
  const individualSignals = degenerate ? [] : series.values.flatMap((value, i) =>
    value !== null && (value < lowerLimit || value > upperLimit) ? [i] : []);
  const movingRangeSignals = degenerate ? [] : movingRanges.flatMap((value, i) =>
    value !== null && value > movingRangeUpperLimit ? [i] : []);
  // Flags are zero-based observation indexes. Stability is a supplied assertion,
  // not a result of these calculations; a short baseline remains exploratory.
  return { xmr: { mean, movingRanges, meanMovingRange, lowerLimit, upperLimit,
    movingRangeUpperLimit, individualSignals, movingRangeSignals, baseline, degenerate } };
}
