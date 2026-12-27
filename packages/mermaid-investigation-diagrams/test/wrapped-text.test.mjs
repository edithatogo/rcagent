import test from 'node:test';
import assert from 'node:assert/strict';
import { labelDifferences, wrappedTextMatches } from './helpers/wrapped-text.mjs';

test('wrapped visible text preserves complete characters and within-line word boundaries', () => {
  assert.equal(wrappedTextMatches(['reco', 'rded_at'], 'recorded_at'), true);
  assert.equal(wrappedTextMatches(['recorded', 'at'], 'recorded at'), true);
  assert.equal(wrappedTextMatches(['recorded', '', 'at'], 'recorded\n at'), true);
  assert.equal(wrappedTextMatches(['recordedat'], 'recorded at'), false);
  assert.equal(wrappedTextMatches(['record', 'at'], 'recorded at'), false);
  assert.equal(wrappedTextMatches(['at', 'recorded'], 'recorded at'), false);
  assert.equal(wrappedTextMatches(['recorded', 'at extra'], 'recorded at'), false);
  assert.equal(wrappedTextMatches(['recorded'], 'recorded at'), false);
  assert.equal(wrappedTextMatches(['#65;', '"quoted"', 'é🧭'], '#65; "quoted" é🧭'), true);
});

test('label comparison retains repetitions, extra text and missing characters', () => {
  const expected = ['field: recorded', 'field: recorded', 'word boundary'];
  const lines = [['field: reco', 'rded'], ['word', 'boundary'], ['field: recorded']];
  assert.deepEqual(labelDifferences(lines,expected), {missing: [], unexpected: []});
  assert.deepEqual(labelDifferences(lines.slice(1),expected), {missing: ['field: recorded'], unexpected: []});
  assert.deepEqual(labelDifferences([['field: record']],['field: recorded']),
    {missing: ['field: recorded'], unexpected: [['field: record']]});
  assert.deepEqual(labelDifferences([['wordboundary']],['word boundary']),
    {missing: ['word boundary'], unexpected: [['wordboundary']]});
});
