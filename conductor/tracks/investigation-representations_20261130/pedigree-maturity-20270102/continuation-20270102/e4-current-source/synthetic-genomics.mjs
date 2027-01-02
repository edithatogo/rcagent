// A worked original synthetic example, not a genotype or clinical inference API.
import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { createHash } from 'node:crypto';
import { exportPedigree, importPedigree } from '../../../../../../packages/mermaid-clinical-diagrams/src/index.mjs';
import { reconstructPedigreeFromReceipt } from '../../../../../../packages/mermaid-clinical-diagrams/src/interchange.mjs';
import { createKinship2Request, pedigreeInverseLimit } from '../../../../../../packages/mermaid-clinical-diagrams/src/analysis-kinship2.mjs';

export async function runSyntheticGenomicsExample(directory) {
  await mkdir(directory);
  const refs = ['SYNTHETIC_SOURCE'];
  const document = { schemaVersion: '0.3.0', kind: 'pedigree', notationProfile: 'nsgc-pedigree-2008-2022-2025corr',
    dataClassification: 'synthetic', id: 'SYNTHETIC_GENOMIC_FAMILY', title: '[Artificial genomic interchange family]',
    sources: [{ id: refs[0], kind: 'synthetic-fixture', label: '[Invented family, assembly, calls and condition; no patient or reference-genome data]' }],
    conditions: [{ id: 'SYNTHETIC_CONDITION', label: '[Artificial condition, not an ontology term]', sourceRefs: refs }],
    persons: ['PARENT_A', 'PARENT_B', 'CHILD'].map(id => ({ id, label: '[' + id + ']', displaySymbol: 'diamond', sourceRefs: refs,
      findings: [{ id: 'FINDING_' + id, conditionId: 'SYNTHETIC_CONDITION', label: '[Explicit artificial condition observation]', status: id === 'CHILD' ? 'present' : 'absent', sourceRefs: refs }],
      molecularResults: [{ id: 'MOLECULAR_' + id, status: 'reported', label: '[Artificial call, not clinical interpretation]',
        gene: 'SYNTHETIC_GENE', variant: 'SYNTHETIC-CONTIG:101:A>G,T', zygosity: id === 'CHILD' ? 'homozygous' : 'heterozygous', sourceRefs: refs }] })),
    unions: [], parentages: [
      { id: 'ASSERTION_A', parentId: 'PARENT_A', childId: 'CHILD', kind: 'genetic', role: 'paternal', contribution: 'sperm', certainty: 'reported', sourceRefs: refs },
      { id: 'ASSERTION_B', parentId: 'PARENT_B', childId: 'CHILD', kind: 'genetic', role: 'maternal', contribution: 'oocyte', certainty: 'reported', sourceRefs: refs },
    ] };
  const genomics = { profile: 'original-synthetic-genomics-example-v1', dataClassification: 'synthetic', familyId: document.id,
    assembly: { id: 'SYNTHETIC-ASSEMBLY-1', contig: 'SYNTHETIC-CONTIG', coordinateSystem: 'one-based', sourceRefs: refs },
    samples: document.persons.map(p => ({ id: 'SAMPLE_' + p.id, subjectId: p.id, familyId: document.id, sourceRefs: refs })),
    variants: [{ id: 'VARIANT_1', assemblyId: 'SYNTHETIC-ASSEMBLY-1', contig: 'SYNTHETIC-CONTIG', position: 101, reference: 'A', alternatives: ['G', 'T'], sourceRefs: refs }],
    genotypes: document.persons.map(p => ({ id: 'CALL_' + p.id, subjectId: p.id, sampleId: 'SAMPLE_' + p.id, variantId: 'VARIANT_1',
      alleles: p.id === 'CHILD' ? ['G', 'G'] : ['A', 'G'], phased: false, ploidy: 2, molecularResultId: 'MOLECULAR_' + p.id, sourceRefs: refs })),
    phenotypes: document.persons.map(p => ({ subjectId: p.id, findingId: 'FINDING_' + p.id, conditionId: 'SYNTHETIC_CONDITION', sourceRefs: refs })) };
  const immutableInput = structuredClone({ document, genomics });
  validateLinks(document, genomics);
  const negatives = [];
  for (const [name, mutate] of [
    ['missing-assembly', g => { g.variants[0].assemblyId = 'UNKNOWN_ASSEMBLY'; }],
    ['wrong-sample-owner', g => { g.genotypes[0].sampleId = 'SAMPLE_CHILD'; }],
    ['duplicate-sample-id', g => { g.samples[1].id = g.samples[0].id; }],
    ['wrong-finding-owner', g => { g.phenotypes[0].findingId = 'FINDING_CHILD'; }],
  ]) {
    const changed = structuredClone(genomics); mutate(changed);
    assert.throws(() => validateLinks(document, changed)); negatives.push({ case: name, outcome: 'rejected' });
  }
  const assumptions = ['diploid-autosomal', 'complete-observed-genotypes', 'no-de-novo-mutation', 'no-genotyping-error', 'explicit-parentage-accepted-for-this-scenario'];
  const a = genomics.genotypes[0].alleles; const b = genomics.genotypes[1].alleles;
  const possible = new Set(a.flatMap(x => b.map(y => [x, y].sort().join('/'))));
  const segregation = [
    { case: 'supplied-child-GG', alleles: ['G', 'G'], expected: 'compatible' },
    { case: 'synthetic-counterfactual-child-TT', alleles: ['T', 'T'], expected: 'incompatible-under-declared-model' },
  ].map(c => ({ ...c, observed: possible.has([...c.alleles].sort().join('/')) ? 'compatible' : 'incompatible-under-declared-model' }));
  for (const c of segregation) assert.equal(c.observed, c.expected);
  const sexByPerson = { PARENT_A: 'male', PARENT_B: 'female', CHILD: 'unknown' };
  const request = createKinship2Request(document, { inheritance: 'diploid-autosomal', founderAssumption: 'unrelated-noninbred', sexByPerson });
  const profiles = [];
  for (const profile of ['plink-fam-categorical-v1', 'phenopackets-v2-pedigree-json-v1']) {
    const result = exportPedigree(document, { profile, sexByPerson, conditionId: 'SYNTHETIC_CONDITION', allowLoss: true });
    const sidecar = { conversion: result.receipt, genomics: structuredClone(genomics), supplementalLosses: leaves(genomics, '/genomics').map(path => ({ path, code: 'EXTERNAL_SIDECAR_ONLY',
      message: 'This reduced pedigree format does not carry sample, genotype, assembly or phenotype linkage metadata.' })) };
    assert.deepEqual(reconstructPedigreeFromReceipt(result.data, sidecar.conversion), document);
    assert.deepEqual(sidecar.genomics, genomics);
    const reduced = importPedigree(result.data, { profile, dataClassification: 'synthetic' });
    assert.notDeepEqual(reduced.document, document, 'Reduced input alone is not canonical reconstruction.');
    await writeFile(resolve(directory, profile + (typeof result.data === 'string' ? '.fam' : '.json')), typeof result.data === 'string' ? result.data : JSON.stringify(result.data, null, 2) + '\n');
    await writeFile(resolve(directory, profile + '.sidecar.json'), JSON.stringify(sidecar, null, 2) + '\n');
    profiles.push({ profile, canonicalLosses: result.losses.length, supplementalFieldLosses: sidecar.supplementalLosses.length, restoredCanonical: true, restoredGenomicSupplement: true,
      targetAloneReconstructsCanonical: false, fullPhenopacketOrPedMapClaim: false });
  }
  assert.deepEqual({ document, genomics }, immutableInput);
  const report = { status: 'pass', dataClassification: 'original-synthetic', familyCount: 1, persons: 3, samples: 3, variants: 1, genotypeCalls: 3,
    declaredAssembly: genomics.assembly.id, modelAssumptions: assumptions, segregation, negativeLinkageCases: negatives, profiles,
    inputSha256: createHash('sha256').update(JSON.stringify(immutableInput)).digest('hex'), inputUnchanged: true,
    inverse: pedigreeInverseLimit('genotype-matrix'), limits: ['Illustrates declared linkage and segregation only; no penetrance, disease causality, diagnosis, parentage discovery or variant classification.',
      'No genotype-based relationship estimator or full genomic-file adapter is implemented.', 'Sidecars contain original source data and must follow the same admission and storage policy as that source.'] };
  for (const [name, value] of [['canonical-source.json', document], ['genomics-source.json', genomics], ['analytical-request.json', request], ['report.json', report]]) await writeFile(resolve(directory, name), JSON.stringify(value, null, 2) + '\n');
  return report;
}

function validateLinks(document, g) {
  assert.equal(g.familyId, document.id); const people = new Map(document.persons.map(p => [p.id, p]));
  assert.equal(new Set(g.samples.map(s => s.id)).size, g.samples.length);
  const samples = new Map(g.samples.map(s => [s.id, s])); const variants = new Map(g.variants.map(v => [v.id, v]));
  for (const s of g.samples) { assert.ok(people.has(s.subjectId)); assert.equal(s.familyId, document.id); }
  for (const v of g.variants) { assert.equal(v.assemblyId, g.assembly.id); assert.equal(v.contig, g.assembly.contig); assert.ok(Number.isInteger(v.position) && v.position > 0); }
  for (const c of g.genotypes) {
    assert.equal(samples.get(c.sampleId)?.subjectId, c.subjectId); const v = variants.get(c.variantId); assert.ok(v);
    assert.ok(people.get(c.subjectId)?.molecularResults.some(m => m.id === c.molecularResultId));
    assert.equal(c.alleles.length, c.ploidy); assert.ok(c.alleles.every(a => [v.reference, ...v.alternatives].includes(a)));
  }
  for (const p of g.phenotypes) assert.ok(people.get(p.subjectId)?.findings.some(f => f.id === p.findingId && f.conditionId === p.conditionId));
}
function leaves(value, path) {
  return value !== null && typeof value === 'object' ? Object.entries(value).flatMap(([key, child]) => leaves(child, path + '/' + key)) : [path];
}
