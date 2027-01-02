// Independent integration-review controls on manual, consumed development motifs.
// No generated-v2 source/oracle, browser, external engine or clinical data.
import assert from 'node:assert/strict';
import { pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';
import { join } from 'node:path';
import { writeFileSync } from 'node:fs';
const root = process.argv[2]; const output = process.argv[3];
const api = await import(pathToFileURL(join(root, 'src/index.mjs')));
const require = createRequire(join(root, 'package.json'));
const { JSDOM } = await import(pathToFileURL(require.resolve('jsdom')));
const rows = [];
const run = (name, operation) => { const startedAt = new Date().toISOString(); try { const observed = operation(); rows.push({ name, startedAt, status: 'pass', observed }); } catch (error) { rows.push({ name, startedAt, status: 'fail', error: { name: error.name, message: error.message, stack: error.stack } }); } writeFileSync(output, JSON.stringify({ scope: 'Independent development controls; no heldout/general qualification claim', rows }, null, 2) + '\n'); };
const person = id => ({ id, label: `[Synthetic review ${id}]`, displaySymbol: 'diamond', sourceRefs: ['S'] });
const family = ids => ({ schemaVersion: '0.3.0', kind: 'pedigree', notationProfile: 'nsgc-pedigree-2008-2022-2025corr', dataClassification: 'synthetic', id: 'DevelopmentReview', title: '[Synthetic integration review]', sources: [{ id: 'S', label: '[Synthetic literal provenance]', kind: 'synthetic-fixture' }], persons: ids.map(person), unions: [], parentages: [] });
const edge = (id, parentId, childId, extra = {}) => ({ id, parentId, childId, kind: 'genetic', certainty: 'reported', sourceRefs: ['S'], ...extra });
const assumed = { assumptions: { inheritance: 'diploid-autosomal', founders: 'unrelated-noninbred', missingParents: 'unrelated-unobserved' }, allowLoss: true };
const strict = { inheritance: 'diploid-autosomal', founderAssumption: 'unrelated-noninbred' };
const code = expected => error => error.diagnostics?.some(item => item.code === expected);

run('Declared public entry points and internal import boundary', () => {
  const names = ['validatePedigree', 'parsePedigree', 'layoutPedigree', 'renderPedigree', 'serializePedigree', 'deserializePedigree', 'assessPedigreeConformance', 'projectPedigreeAnalysis', 'projectPedigreeForKinship2', 'createKinship2Request', 'acceptKinship2Result', 'exportPedigree', 'importPedigree', 'exportProfiledPedigree', 'importProfiledPedigree', 'reconstructPedigreeFromReceipt'];
  names.forEach(name => assert.equal(typeof api[name], 'function', name)); assert.equal(Object.hasOwn(api, 'decodeReducedImport'), false);
  assert.equal(api.PEDIGREE_ANALYSIS_PROFILE.id, 'explicit-diploid-autosomal-v1');
  assert.equal(api.PEDIGREE_NOTATION_PROFILE.id, 'nsgc-2025corr-source-assertions');
  return { functionsObserved: names.length, internalDecoderNotRootExported: true };
});

run('Literal identity, uncertainty and source metadata survive diagnostics and SVG', () => {
  const source = family(['X', 'Y', 'C']); source.persons[0].displaySymbol = 'circle';
  source.persons[0].gender = { status: 'reported', value: 'trans man', sourceRefs: ['S'] };
  source.persons[0].sexAssignedAtBirth = { status: 'unknown', sourceRefs: ['S'] };
  source.persons[1].gender = { status: 'not-recorded', sourceRefs: ['S'] };
  source.parentages = [edge('XC', 'X', 'C', { certainty: 'uncertain' }), edge('YC', 'Y', 'C', { kind: 'social' })];
  const original = structuredClone(source); assert.equal(api.validatePedigree(source).valid, true);
  assert.deepEqual(api.deserializePedigree(api.serializePedigree(source)), original);
  const report = api.assessPedigreeConformance(source); const gender = report.diagnostics.find(item => item.ruleId === 'N01' && item.path === '/persons/0/displaySymbol');
  assert.equal(gender.state, 'violation'); assert.equal(gender.observed.gender.value, 'trans man'); assert.equal(report.renderedGeometry, 'not-assessed'); assert.equal(report.clinicalTruth, 'not-assessed');
  assert.equal(report.diagnostics.find(item => item.ruleId === 'N09' && item.path === '/parentages/0').state, 'partial');
  gender.observed.gender.value = 'changed report only'; assert.deepEqual(source, original);
  const svg = api.renderPedigree(source, { id: 'independent-development-review' }); const dom = new JSDOM(svg, { contentType: 'image/svg+xml' });
  try { const metadata = JSON.parse(dom.window.document.querySelector('.pedigree-source-metadata').textContent); assert.deepEqual(metadata.source, original); } finally { dom.window.close(); }
  assert.deepEqual(source, original); return { sourcePreserved: true, uncertaintyPreserved: true, reportEditsIsolated: true, completeSourceMetadataObserved: true, browserQualification: false };
});

run('Missing-parent analytical assumptions remain distinct', () => {
  const source = family(['X', 'C']); source.parentages = [edge('XC', 'X', 'C', { role: 'paternal' })]; const before = structuredClone(source);
  const result = api.projectPedigreeAnalysis(source, assumed); assert.equal(result.profileId, 'autosomal-dag-v1'); assert.equal(result.rows.find(row => row.individualId === 'C').maternalId, null); assert.deepEqual(result.retainedSource, before);
  assert.throws(() => api.projectPedigreeForKinship2(source, strict), code('INCOMPLETE_DIPLOID_PARENTAGE')); assert.deepEqual(source, before);
  return { assumedProfile: result.profileId, strictAbstention: 'INCOMPLETE_DIPLOID_PARENTAGE', noCanonicalParentInvented: true };
});

run('Selected scenario remains conditional and non-genetic assertions stay excluded', () => {
  const source = family(['X', 'Y', 'Z', 'C']); source.parentageHypotheses = ['H1', 'H2'].map(id => ({ id, label: `[Synthetic ${id}]`, sourceRefs: ['S'] }));
  source.parentages = [edge('X1', 'X', 'C', { role: 'paternal', certainty: 'uncertain', hypothesisId: 'H1' }), edge('Y1', 'Y', 'C', { role: 'maternal', certainty: 'uncertain', hypothesisId: 'H1' }), edge('Z2', 'Z', 'C', { role: 'paternal', certainty: 'uncertain', hypothesisId: 'H2' }), edge('Y2', 'Y', 'C', { role: 'maternal', certainty: 'uncertain', hypothesisId: 'H2' }), edge('Social', 'Z', 'C', { kind: 'social' })];
  const before = structuredClone(source); assert.equal(api.validatePedigree(source).valid, true);
  const a = api.projectPedigreeAnalysis(source, { ...assumed, hypothesisId: 'H1' }); const b = api.projectPedigreeForKinship2(source, { ...strict, hypothesisId: 'H1' });
  assert.equal(a.conditionalAssertions.length, 2); assert.equal(a.excludedAssertions.length, 3); assert.equal(b.excludedAssertions.length, 3); assert.deepEqual(b.edges.map(item => [item.id, item.certainty, item.hypothesisId]), [['X1', 'uncertain', 'H1'], ['Y1', 'uncertain', 'H1']]);
  assert.deepEqual(a.retainedSource, before); assert.deepEqual(b.canonicalSource, before); assert.deepEqual(source, before);
  return { selectedEdges: 2, excludedAssertionsEachProfile: 3, originalUncertaintyAndHypothesesPreserved: true };
});

run('Supplied relatedness and monozygotic sharing constrain founder assumptions', () => {
  const related = family(['X', 'Y']); related.unions = [{ id: 'U', memberIds: ['X', 'Y'], certainty: 'reported', sourceRefs: ['S'], consanguinity: { status: 'present', sourceRefs: ['S'] } }];
  assert.throws(() => api.projectPedigreeAnalysis(related, assumed), code('UNRESOLVED_CONSANGUINITY')); assert.throws(() => api.projectPedigreeForKinship2(related, strict), code('UNRESOLVED_CONSANGUINITY'));
  const mz = family(['X', 'Y']); mz.multipleBirths = [{ id: 'M', memberIds: ['X', 'Y'], zygosity: 'monozygotic', sourceRefs: ['S'] }];
  assert.throws(() => api.projectPedigreeAnalysis(mz, assumed), code('MZ_FOUNDER_ASSUMPTION_CONFLICT')); assert.throws(() => api.projectPedigreeForKinship2(mz, strict), code('MZ_FOUNDER_ASSUMPTION_CONFLICT'));
  const explicit = family(['X', 'Y', 'C', 'D']); explicit.parentages = ['C', 'D'].flatMap(id => [edge('X' + id, 'X', id, { role: 'paternal' }), edge('Y' + id, 'Y', id, { role: 'maternal' })]); explicit.multipleBirths = [{ id: 'M', memberIds: ['C', 'D'], zygosity: 'monozygotic', sourceRefs: ['S'] }];
  assert.deepEqual(api.projectPedigreeForKinship2(explicit, strict).monozygoticGroups, [['C', 'D']]); assert.deepEqual(api.projectPedigreeAnalysis(explicit, assumed).monozygoticGroups[0].memberIds, ['C', 'D']);
  return { impossibleFounderCombinationRejectedInBothProfiles: true, explicitCommonParentMZAcceptedInBothProfiles: true };
});

run('Quantitative clinical import admits the final canonical representation once', () => {
  const input = 'F X 0 0 0 0\nF Y 0 0 0 -9\nF C 0 0 0 1.25\n'; const calls = [];
  const options = { profile: 'plink-fam-quantitative-v1', dataClassification: 'clinical', quantitative: { traitId: '[Synthetic trait]', unit: '[Synthetic unit]', missingValue: -9 }, admission: { authority: '[Synthetic development control]', purpose: '[Final admission review]', authorize(document, context) { assert.ok(Object.isFrozen(document) && Object.isFrozen(document.persons) && Object.isFrozen(context)); calls.push({ document: structuredClone(document), context: structuredClone(context) }); return !document.conditions && document.persons.every(person => !person.findings); } } };
  const result = api.importPedigree(input, options); assert.equal(calls.length, 1); assert.equal(calls[0].context.operation, 'import'); assert.deepEqual(calls[0].document, result.document); assert.deepEqual(result.quantitative.valuesByPerson, { P1: 0, P2: null, P3: 1.25 }); assert.equal(result.sourcePreserved, input);
  let denied = 0; assert.throws(() => api.importProfiledPedigree(input, { ...options, admission: { ...options.admission, authorize() { denied += 1; return false; } } })); assert.equal(denied, 1);
  return { allowedCallbackCount: calls.length, deniedCallbackCount: denied, zeroRetained: true, missingRetainedAsNull: true, finalDocumentAdmitted: true, supplementaryHostPolicyStillRequired: true };
});

run('Named receipts preserve literal source and explicit external mappings', () => {
  const source = family(['X', 'Y', 'C']); source.persons[0].gender = { status: 'reported', value: 'trans man', sourceRefs: ['S'] }; source.persons[0].displaySymbol = 'circle'; source.parentages = [edge('XC', 'X', 'C', { certainty: 'uncertain' }), edge('YC', 'Y', 'C', { kind: 'social' })]; const before = structuredClone(source);
  const converted = api.exportProfiledPedigree(source, { profile: 'phenopackets-v2-pedigree-json-v1', allowLoss: true, sexByPerson: { X: 'female', Y: 'male', C: 'unknown' }, externalIds: { X: 'outside-X', Y: 'outside-Y', C: 'outside-C' } });
  assert.equal(converted.data.persons[0].sex, 'FEMALE'); assert.equal(converted.data.persons[0].individualId, 'outside-X'); assert.equal(converted.data.persons[2].paternalId, '0'); assert.equal(converted.data.persons[2].maternalId, '0');
  assert.ok(converted.losses.some(loss => loss.path === '/persons/0/gender/value')); assert.ok(converted.losses.some(loss => loss.path === '/parentages/0/certainty'));
  assert.deepEqual(api.reconstructPedigreeFromReceipt(converted.data, converted.receipt), before); assert.deepEqual(source, before);
  assert.throws(() => api.exportProfiledPedigree(source, { profile: 'fhir-r5-family-history-v1', allowLoss: true }), code('UNSUPPORTED_PROFILE'));
  const mito = family(['X', 'C']); mito.parentages = [edge('XC', 'X', 'C', { role: 'paternal', contribution: 'mitochondrial' })];
  assert.throws(() => api.exportProfiledPedigree(mito, { profile: 'plink-fam-categorical-v1', allowLoss: true }), code('UNSUPPORTED_GENETIC_CONTRIBUTION'));
  return { sidecarCanonicalEquality: true, externalSexNotInferredFromGlyph: true, uncertainAndSocialEdgesNotExportedAsGenetic: true, unsupportedProfilesAndContributionsAbstain: true };
});

run('Engine result conventions reorder IDs without claiming numerical attestation', () => {
  const source = family(['X', 'Y', 'C']); source.parentages = [edge('XC', 'X', 'C', { role: 'paternal' }), edge('YC', 'Y', 'C', { role: 'maternal' })]; const options = { ...strict, sexByPerson: { X: 'male', Y: 'female', C: 'unknown' } }; const request = api.createKinship2Request(source, options);
  const result = api.acceptKinship2Result(source, options, { requestIdentity: request.requestIdentity, ids: ['C', 'Y', 'X'], kinship: [[0.5, 0.25, 0.25], [0.25, 0.5, 0], [0.25, 0, 0.5]], engine: { name: 'kinship2', version: 'manual-development-envelope', source: '[Synthetic literal trio matrix; engine not executed]' } });
  assert.deepEqual(result.ids, ['X', 'Y', 'C']); assert.deepEqual(result.kinship, [[0.5, 0, 0.25], [0, 0.5, 0.25], [0.25, 0.25, 0.5]]); assert.deepEqual(result.inbreeding, [0, 0, 0]); assert.equal(result.validation, 'request-identity-shape-conventions-only'); assert.equal(result.independentNumericalQualification, 'requires-source-bound-execution-receipt');
  return { idsReorderedExactly: true, conventionChecksOnly: true, externalEngineExecuted: false };
});

console.log(JSON.stringify({ groups: rows.length, pass: rows.filter(row => row.status === 'pass').length, fail: rows.filter(row => row.status === 'fail').length, heldoutInvocations: 0, browserInvocations: 0, externalEngineInvocations: 0 }));
process.exitCode = rows.every(row => row.status === 'pass') ? 0 : 1;
