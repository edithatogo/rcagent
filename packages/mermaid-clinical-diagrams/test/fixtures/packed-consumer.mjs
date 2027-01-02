// This source-only fixture is copied verbatim into a fresh installed consumer.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createMermaid } from 'mermaid';
import * as api from '@rcagent/mermaid-clinical-diagrams';

const packageUrl = new URL(import.meta.resolve('@rcagent/mermaid-clinical-diagrams/package.json'));
const metadata = JSON.parse(await readFile(packageUrl, 'utf8'));
assert.equal(metadata.version, process.argv[2]);
const names = ['PedigreeInterchangeError', 'PedigreeSyntaxError', 'assertStandalonePedigreeSource', 'assertStandaloneSvg', 'assessPedigreeConformance', 'createPedigreeDiagram', 'deserializePedigree', 'exportPedigree', 'importPedigree', 'layoutPedigree', 'parsePedigree', 'pedigreeDiagram', 'projectPedigreeAnalysis', 'projectPedigreeAnalysisDag', 'PEDIGREE_NOTATION_PROFILE', 'PedigreeConformanceError', 'PEDIGREE_ANALYSIS_PROFILE', 'PedigreeAnalysisError', 'projectPedigreeForKinship2', 'createKinship2Request', 'acceptKinship2Result', 'pedigreeInverseLimit', 'PEDIGREE_INTERCHANGE_PROFILES', 'getPedigreeInterchangeProfile', 'exportProfiledPedigree', 'importProfiledPedigree', 'reconstructPedigreeFromReceipt', 'assessGedcomParentageAssertion', 'registerClinicalDiagrams', 'renderPedigree', 'renderStandalonePedigree', 'serializePedigree', 'validatePedigree'];
assert.deepEqual(Object.keys(api).sort(), names.sort());
const source = await readFile(new URL('examples/basic.mmd', packageUrl), 'utf8');
const document = api.parsePedigree(source);
assert.deepEqual(api.deserializePedigree(api.serializePedigree(document)), document);
assert.throws(() => api.parsePedigree(source.replace('data synthetic', 'data clinical')));
const sourceProfile = api.assessPedigreeConformance(document, { profile: 'source-preserving-canonical-v1' });
assert.equal(sourceProfile.state, 'unsupported');
const notationProfile = api.assessPedigreeConformance(document);
assert.equal(notationProfile.profileId, 'nsgc-2025corr-source-assertions');
assert.equal(notationProfile.renderedGeometry, 'not-assessed');
assert.equal(notationProfile.clinicalTruth, 'not-assessed');
assert.equal(notationProfile.diagnostics.find(result => result.ruleId === 'N13').state, 'not-assessed');
const analyticalOptions = {
  assumptions: { inheritance: 'diploid-autosomal', founders: 'unrelated-noninbred', missingParents: 'unrelated-unobserved' },
  parentSlots: { C: { paternal: 'A', maternal: 'B' }, D: { paternal: 'A', maternal: 'B' } },
};
assert.throws(() => api.projectPedigreeAnalysisDag(document, analyticalOptions), api.PedigreeInterchangeError);
const analysis = api.projectPedigreeAnalysisDag(document, { ...analyticalOptions, allowLoss: true });
assert.equal(analysis.profileId, 'autosomal-dag-v1');
assert.equal(analysis.lossless, false);
assert.deepEqual(analysis.rows.find(row => row.individualId === 'C'), {
  individualId: 'C', paternalId: 'A', maternalId: 'B', sex: 'unknown', sourceParentageIds: ['AC', 'BC'],
});
assert.deepEqual(analysis.retainedSource, document);
assert.ok(analysis.losses.length > 0);

// Literal synthetic API fixture; no numerical engine is executed here.
const beforeProfiles = api.serializePedigree(document);
const strictOptions = {
  inheritance: 'diploid-autosomal', founderAssumption: 'unrelated-noninbred',
  parentSlots: analyticalOptions.parentSlots,
  sexByPerson: { A: 'male', B: 'female', C: 'unknown', D: 'unknown' },
};
const strictProjection = api.projectPedigreeForKinship2(document, {
  inheritance: strictOptions.inheritance, founderAssumption: strictOptions.founderAssumption,
});
assert.equal(strictProjection.profile, 'explicit-diploid-autosomal-v1');
assert.deepEqual(strictProjection.canonicalSource, document);
const request = api.createKinship2Request(document, strictOptions);
assert.deepEqual(request.rows, [
  { id: 'A', father: null, mother: null, sex: 1 }, { id: 'B', father: null, mother: null, sex: 2 },
  { id: 'C', father: 'A', mother: 'B', sex: 3 }, { id: 'D', father: 'A', mother: 'B', sex: 3 },
]);
const suppliedMatrix = {
  requestIdentity: request.requestIdentity, ids: ['A', 'B', 'C', 'D'],
  kinship: [[0.5, 0, 0.25, 0.25], [0, 0.5, 0.25, 0.25], [0.25, 0.25, 0.5, 0.25], [0.25, 0.25, 0.25, 0.5]],
  engine: { name: 'kinship2', version: '1.9.6.2', source: 'Synthetic API fixture; no engine executed in this consumer' },
};
const accepted = api.acceptKinship2Result(document, strictOptions, suppliedMatrix);
assert.equal(accepted.validation, 'request-identity-shape-conventions-only');
assert.deepEqual(accepted.inbreeding, [0, 0, 0, 0]);
assert.equal(accepted.additiveRelationship[2][3], 0.5);
assert.throws(() => api.acceptKinship2Result(document, strictOptions, { ...suppliedMatrix, requestIdentity: 'different-request' }), api.PedigreeAnalysisError);
assert.equal(api.pedigreeInverseLimit('kinship-matrix').code, 'NON_IDENTIFIABLE_INVERSE');
for (const profile of ['plink-fam-categorical-v1', 'phenopackets-v2-pedigree-json-v1']) {
  const exported = api.exportPedigree(document, { profile, allowLoss: true, parentSlots: strictOptions.parentSlots, sexByPerson: strictOptions.sexByPerson });
  assert.equal(exported.lossless, false); assert.ok(exported.losses.length > 0);
  assert.deepEqual(api.reconstructPedigreeFromReceipt(exported.data, exported.receipt), document);
  const imported = api.importPedigree(exported.data, { profile, dataClassification: 'synthetic' });
  assert.equal(imported.document.persons.length, 4);
  assert.equal(imported.document.parentages.filter(edge => edge.kind === 'genetic').length, 4);
  assert.equal(imported.document.persons.every(person => person.gender === undefined), true);
}
const genealogy = api.assessGedcomParentageAssertion({
  profile: 'gedcom7-relationship-assertions-v1', dataClassification: 'synthetic', familyId: 'F', childId: 'C',
  familyRolePointers: { HUSB: 'A', WIFE: 'B' }, pedigree: 'BIRTH', sourceRefs: ['S1'],
});
assert.deepEqual(genealogy.geneticEdges, []); assert.deepEqual(genealogy.inferredSex, []);
assert.equal(api.serializePedigree(document), beforeProfiles);

const direct = createMermaid();
await api.registerClinicalDiagrams(direct);
const lazy = createMermaid();
const detectorModule = await import(new URL(metadata.mermaid.detector, packageUrl));
assert.equal(typeof detectorModule.default, 'function');
let loads = 0;
await lazy.registerPlugins([{
  manifest: metadata.mermaid,
  detector: detectorModule.default,
  load: () => { loads++; return import(new URL(metadata.mermaid.entry, packageUrl)); },
}]);
assert.equal(loads, 0, 'Manifest entry must remain lazy until rendering');

const renders = [];
for (const [registration, host] of [['public-helper', direct], ['manifest-declared-lazy', lazy]]) {
  for (const theme of ['default', 'dark']) {
    const rendered = await api.renderStandalonePedigree(host, `installed-${registration}-${theme}`, source, theme);
    assert.equal(rendered.diagramType, 'rcagent-pedigree');
    assert.deepEqual(rendered.warnings, []);
    assert.deepEqual(rendered.document, document);
    const match = /<desc\b[^>]*class="pedigree-source-metadata"[^>]*>([\s\S]*?)<\/desc>/u.exec(rendered.svg);
    assert.ok(match);
    const entities = { '&amp;': '&', '&quot;': '"', '&apos;': "'", '&lt;': '<', '&gt;': '>' };
    const retained = JSON.parse(match[1].replace(/&(?:amp|quot|apos|lt|gt);/gu, entity => entities[entity]));
    assert.equal(retained.version, metadata.version);
    assert.deepEqual(retained.source, document);
    renders.push({ registration, theme, svgBytes: Buffer.byteLength(rendered.svg), warnings: 0 });
  }
}
assert.equal(loads, 1, 'The native runtime should cache the loaded plugin');
console.log(JSON.stringify({ installedVersion: metadata.version, publicExports: names, document, renders }));
