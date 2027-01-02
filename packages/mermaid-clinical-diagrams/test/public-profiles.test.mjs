import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as api from '@rcagent/mermaid-clinical-diagrams';

const document = () => api.parsePedigree(`pedigree-beta
data synthetic
id PUBLIC_PROFILES
source S "Original synthetic integration case"
person A "[Person A]" symbol=diamond source=S
person B "[Person B]" symbol=diamond source=S
person C "[Person C]" symbol=diamond source=S
parent AC A -> C role=paternal certainty=reported source=S
parent BC B -> C role=maternal certainty=reported source=S`);

test('public conformance API exposes the bounded source profile without claiming rendered inspection', () => {
  assert.equal(typeof api.assessPedigreeConformance, 'function');
  const input = document();
  const result = api.assessPedigreeConformance(input);
  assert.equal(result.structuralValidity, 'valid');
  assert.equal(result.profileId, 'nsgc-2025corr-source-assertions');
  assert.equal(result.diagnostics.find(row => row.ruleId === 'N13').state, 'not-assessed');
  assert.equal(result.renderedGeometry, 'not-assessed');
  assert.equal(result.clinicalTruth, 'not-assessed');
  assert.equal(api.assessPedigreeConformance(input, { profile: 'source-preserving-canonical-v1' }).state, 'unsupported');
});

test('public analysis API retains explicit roles, unknown sex and complete canonical source', () => {
  assert.equal(typeof api.projectPedigreeAnalysisDag, 'function');
  const input = document();
  const result = api.projectPedigreeAnalysisDag(input, {
    assumptions: { inheritance: 'diploid-autosomal', founders: 'unrelated-noninbred', missingParents: 'unrelated-unobserved' },
    allowLoss: true,
  });
  assert.equal(result.profileId, 'autosomal-dag-v1');
  assert.equal(result.lossless, false);
  assert.deepEqual(result.rows.find(row => row.individualId === 'C'), {
    individualId: 'C', paternalId: 'A', maternalId: 'B', sex: 'unknown', sourceParentageIds: ['AC', 'BC'],
  });
  assert.deepEqual(result.retainedSource, input);
  assert.notEqual(result.retainedSource, input);
  assert.ok(result.losses.length > 0);
});
