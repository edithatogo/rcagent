// This source-only fixture is copied verbatim into a fresh installed consumer.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createMermaid } from 'mermaid';
import * as api from '@rcagent/mermaid-clinical-diagrams';

const packageUrl = new URL(import.meta.resolve('@rcagent/mermaid-clinical-diagrams/package.json'));
const metadata = JSON.parse(await readFile(packageUrl, 'utf8'));
assert.equal(metadata.version, process.argv[2]);
const names = ['PedigreeInterchangeError', 'PedigreeSyntaxError', 'assertStandalonePedigreeSource', 'assertStandaloneSvg', 'assessPedigreeConformance', 'createPedigreeDiagram', 'deserializePedigree', 'exportPedigree', 'importPedigree', 'layoutPedigree', 'parsePedigree', 'pedigreeDiagram', 'projectPedigreeAnalysis', 'registerClinicalDiagrams', 'renderPedigree', 'renderStandalonePedigree', 'serializePedigree', 'validatePedigree'];
assert.deepEqual(Object.keys(api).sort(), names.sort());
const source = await readFile(new URL('examples/basic.mmd', packageUrl), 'utf8');
const document = api.parsePedigree(source);
assert.deepEqual(api.deserializePedigree(api.serializePedigree(document)), document);
assert.throws(() => api.parsePedigree(source.replace('data synthetic', 'data clinical')));
const sourceProfile = api.assessPedigreeConformance(document, { profile: 'source-preserving-canonical-v1' });
assert.equal(sourceProfile.status, 'conformant');
const notationProfile = api.assessPedigreeConformance(document);
assert.equal(notationProfile.status, 'partial');
assert.equal(notationProfile.results.find(result => result.requirementId === 'NP-GEOMETRY').state, 'not-assessed');
const analyticalOptions = {
  assumptions: { inheritance: 'diploid-autosomal', founders: 'unrelated-noninbred', missingParents: 'unrelated-unobserved' },
  parentSlots: { C: { paternal: 'A', maternal: 'B' }, D: { paternal: 'A', maternal: 'B' } },
};
assert.throws(() => api.projectPedigreeAnalysis(document, analyticalOptions), api.PedigreeInterchangeError);
const analysis = api.projectPedigreeAnalysis(document, { ...analyticalOptions, allowLoss: true });
assert.equal(analysis.profileId, 'autosomal-dag-v1');
assert.equal(analysis.lossless, false);
assert.deepEqual(analysis.rows.find(row => row.individualId === 'C'), {
  individualId: 'C', paternalId: 'A', maternalId: 'B', sex: 'unknown', sourceParentageIds: ['AC', 'BC'],
});
assert.deepEqual(analysis.retainedSource, document);
assert.ok(analysis.losses.length > 0);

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
