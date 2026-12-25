import test from 'node:test';
import assert from 'node:assert/strict';
import { wrappedTextMatches } from './helpers/wrapped-text.mjs';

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
