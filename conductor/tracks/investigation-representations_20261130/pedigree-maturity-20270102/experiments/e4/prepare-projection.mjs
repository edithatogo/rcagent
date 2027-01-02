import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { resolve, join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { isDeepStrictEqual } from 'node:util';

const [sourceRootArgument, outputArgument, inputsArgument] = process.argv.slice(2);
if (!sourceRootArgument || !outputArgument) throw new Error('Usage: node prepare-projection.mjs CANDIDATE_REPOSITORY NEW_OUTPUT [FROZEN_INPUTS]');
const sourceRoot = resolve(sourceRootArgument); const output = resolve(outputArgument);
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const readJson = async url => JSON.parse(await readFile(url, 'utf8'));
const inputsLocation = inputsArgument ? resolve(inputsArgument) : new URL('./projection-inputs.json', import.meta.url);
const inputs = await readJson(inputsLocation);
const corpus = await readJson(new URL('./corpus.json', import.meta.url));
const identity = await readJson(new URL('./genomic-identity-fixture.json', import.meta.url));
await mkdir(output, { recursive: false });
const receipt = { schemaVersion: 1, startedAt: new Date().toISOString(), status: 'running', candidateRevision: inputs.candidateRevision, records: [] };
const writeJson = (name, data) => writeFile(join(output, name), JSON.stringify(data, null, 2) + '\n', { flag: 'wx' });
const check = (checks, name, observed, expected) => checks.push({ name, passed: isDeepStrictEqual(observed, expected), observed, expected });
const sortedRows = rows => rows.map(row => Object.fromEntries(['individualId', 'paternalId', 'maternalId', 'sex'].map(key => [key, row[key]]))).sort((a, b) => a.individualId.localeCompare(b.individualId, 'en'));
try {
  assert.equal(execFileSync('git', ['rev-parse', 'HEAD'], { cwd: sourceRoot, encoding: 'utf8' }).trim(), inputs.candidateRevision);
  assert.equal(execFileSync('git', ['status', '--porcelain', '--untracked-files=no'], { cwd: sourceRoot, encoding: 'utf8' }).trim(), '');
  const packageRoot = join(sourceRoot, 'packages/mermaid-clinical-diagrams');
  const { projectPedigreeAnalysis } = await import(pathToFileURL(join(packageRoot, 'src/analysis.mjs')).href);
  const { serializePedigree, deserializePedigree, exportPedigree, importPedigree } = await import(pathToFileURL(join(packageRoot, 'src/interchange.mjs')).href);
  receipt.sourceSha256 = Object.fromEntries(await Promise.all(['src/analysis.mjs', 'src/interchange.mjs', 'src/pedigree.mjs', 'schema/pedigree.schema.json'].map(async path => [path, sha256(await readFile(join(packageRoot, path)))])));
  receipt.inputSha256 = { projectionInputs: sha256(await readFile(inputsLocation)), ...Object.fromEntries(await Promise.all(['corpus.json', 'genomic-identity-fixture.json'].map(async name => [name, sha256(await readFile(new URL('./' + name, import.meta.url)))]))) };
  const projectedCorpus = { ...corpus, studyId: 'pedigree-E4-projected-numerical-v1', candidateRevision: inputs.candidateRevision, cases: [] };
  for (const fixture of inputs.cases) {
    const checks = [];
    try {
      const before = structuredClone(fixture.document);
      const result = projectPedigreeAnalysis(fixture.document, fixture.options);
      check(checks, 'explicit_rows_preserved', sortedRows(result.rows), sortedRows(fixture.expectedRows));
      check(checks, 'source_unchanged', fixture.document, before);
      check(checks, 'retained_source_canonical_roundtrip', deserializePedigree(serializePedigree(result.retainedSource)), before);
      check(checks, 'assumptions_preserved', result.assumptions, corpus.assumptions);
      check(checks, 'projection_acknowledges_loss', result.lossless, false);
      check(checks, 'source_title_loss_visible', result.losses.some(item => item.path === '/title'), true);
      const visited = new Set();
      check(checks, 'topological_order', result.rows.every(row => { const ready = [row.paternalId, row.maternalId].every(parent => parent === null || visited.has(parent)); visited.add(row.individualId); return ready; }), true);
      check(checks, 'relation_ids_trace_each_child', result.rows.every(row => isDeepStrictEqual(row.sourceParentageIds, before.parentages.filter(edge => edge.childId === row.individualId).map(edge => edge.id).sort())), true);
      check(checks, 'explicit_mz_groups_preserved', result.monozygoticGroups, (before.multipleBirths ?? []).map(group => ({ id: group.id, memberIds: group.memberIds, sourceRefs: group.sourceRefs })));
      await writeJson(fixture.id + '-projection.json', result);
      projectedCorpus.cases.push({ ...corpus.cases.find(item => item.id === fixture.id), rows: result.rows, monozygoticGroups: result.monozygoticGroups });
      receipt.records.push({ id: fixture.id, outcome: checks.every(item => item.passed) ? 'passed' : 'failed', checks });
    } catch (error) {
      receipt.records.push({ id: fixture.id, outcome: 'execution_error', error: error.message, diagnostics: error.diagnostics ?? [], checks });
    }
  }
  await writeJson('projected-numerical-corpus.json', projectedCorpus);
  for (const fixture of inputs.rejectionCases ?? []) {
    const checks = [];
    try {
      projectPedigreeAnalysis(fixture.document, fixture.options);
      check(checks, 'required_explicit_rejection', 'accepted', fixture.expectedCode);
    } catch (error) {
      check(checks, 'required_explicit_rejection', error.diagnostics?.some(item => item.code === fixture.expectedCode) ?? false, true);
      checks.at(-1).diagnostics = error.diagnostics ?? [];
      checks.at(-1).message = error.message;
    }
    receipt.records.push({ id: fixture.id, outcome: checks.every(item => item.passed) ? 'passed' : 'failed', checks });
  }
  const checks = []; const original = structuredClone(identity.canonical); const sidecar = identity.sidecar;
  const canonical = serializePedigree(original);
  await writeFile(join(output, 'genomics-canonical.json'), canonical, { flag: 'wx' });
  await writeJson('genomics-sidecar.json', sidecar);
  const restored = deserializePedigree(await readFile(join(output, 'genomics-canonical.json'), 'utf8'));
  const restoredSidecar = await readJson(join(output, 'genomics-sidecar.json'));
  check(checks, 'canonical_exact_roundtrip', restored, original);
  check(checks, 'external_sidecar_exact_roundtrip', restoredSidecar, sidecar);
  check(checks, 'subject_ids', restored.persons.map(person => person.id), identity.truth.subjectIds);
  check(checks, 'sample_ids', sidecar.samples.map(sample => sample.id), identity.truth.sampleIds);
  check(checks, 'one_sample_per_declared_subject', sidecar.samples.map(sample => sample.subjectId), identity.truth.subjectIds);
  check(checks, 'sample_identity_unique', new Set(sidecar.samples.map(sample => sample.id)).size, sidecar.samples.length);
  check(checks, 'genotype_count', sidecar.genotypes.length, identity.truth.genotypeCount);
  check(checks, 'assembly_identity', sidecar.assembly.id, identity.truth.assemblyId);
  check(checks, 'variant_identities', sidecar.variants.map(variant => variant.id), identity.truth.variantIds);
  const samples = new Map(sidecar.samples.map(sample => [sample.id, sample]));
  const variants = new Map(sidecar.variants.map(variant => [variant.id, variant]));
  const provenance = new Set(sidecar.provenance.map(item => item.id));
  check(checks, 'genotype_sample_variant_provenance_links', sidecar.genotypes.every(genotype => samples.has(genotype.sampleId) && variants.has(genotype.variantId) && provenance.has(genotype.provenanceId)), true);
  check(checks, 'variant_assembly_links', sidecar.variants.every(variant => variant.assemblyId === sidecar.assembly.id && variant.contig === sidecar.assembly.contig), true);
  check(checks, 'phenotype_subject_condition_identity', sidecar.phenotypes.every(phenotype => phenotype.phenotypeId === identity.truth.phenotypeId && restored.persons.some(person => person.id === phenotype.subjectId && person.findings.some(finding => finding.conditionId === phenotype.canonicalConditionId && finding.status === phenotype.status))), true);
  check(checks, 'provenance_source_links', sidecar.provenance.every(item => restored.sources.some(source => source.id === item.canonicalSourceId)), true);
  const genotypeFor = (subjectId, variantId) => sidecar.genotypes.find(item => samples.get(item.sampleId).subjectId === subjectId && item.variantId === variantId);
  for (const truth of identity.truth.transmissions) {
    const child = genotypeFor(truth.childId, truth.variantId);
    const father = genotypeFor(truth.paternalId, truth.variantId); const mother = genotypeFor(truth.maternalId, truth.variantId);
    check(checks, 'known_truth_allelic_compatibility_' + truth.childId + '_' + truth.variantId, father.alleles.includes(truth.paternalAllele) && mother.alleles.includes(truth.maternalAllele) && isDeepStrictEqual([...child.alleles].sort(), [truth.paternalAllele, truth.maternalAllele].sort()), true);
  }
  const reductions = [];
  for (const format of ['plink-fam', 'phenopackets-v2']) {
    const reduced = exportPedigree(restored, { ...identity.exportOptions, format });
    const imported = importPedigree(reduced.data, { format, dataClassification: 'synthetic' });
    const reexported = exportPedigree(imported.document, { ...imported.mappings, allowLoss: true, format });
    check(checks, format + '_reduced_fields_roundtrip', reexported.data, reduced.data);
    check(checks, format + '_identity_mapping', Object.values(imported.mappings.externalIds).sort(), [...identity.truth.subjectIds].sort());
    check(checks, format + '_explicit_molecular_loss', reduced.losses.some(item => item.path.startsWith('/persons/2/molecularResults/')), true);
    check(checks, format + '_explicit_source_provenance_loss', reduced.losses.some(item => item.path.startsWith('/sources/')), true);
    check(checks, format + '_reported_lossy', reduced.lossless, false);
    await writeJson('genomics-' + format + '-roundtrip.json', { exported: reduced, imported, reexported, externalSidecarDisposition: 'Retained separately; target format contains no sample/genotype/assembly identity sidecar.' });
    reductions.push({ format, lossCount: reduced.losses.length });
  }
  const rejects = (name, action) => {
    try { action(); checks.push({ name, passed: false, observed: 'accepted', expected: 'explicit_rejection' }); }
    catch (error) { checks.push({ name, passed: true, observed: 'explicit_rejection', message: error.message, diagnostics: error.diagnostics ?? [] }); }
  };
  rejects('loss_acknowledgement_required', () => exportPedigree(restored, { ...identity.exportOptions, allowLoss: false, format: 'plink-fam' }));
  const fam = exportPedigree(restored, { ...identity.exportOptions, format: 'plink-fam' }).data;
  rejects('genotype_bearing_ped_not_misread_as_fam', () => importPedigree(fam.trim().split('\n')[0] + '\tA\tC\n', { format: 'plink-fam', dataClassification: 'synthetic' }));
  rejects('matrix_inverse_is_not_an_import_format', () => importPedigree([[1, 0.5], [0.5, 1]], { format: 'relationship-matrix', dataClassification: 'synthetic' }));
  const genomicRecord = { id: 'PM-A03', outcome: checks.every(item => item.passed) ? 'passed' : 'failed', checks, reductions, sidecarStatus: 'Explicit research-only external component; no canonical schema extension or full genomic-standard conformance', limitations: identity.truth.limitations };
  receipt.records.push(genomicRecord);
  await writeJson('genomics-identity-receipt.json', genomicRecord);
  receipt.status = receipt.records.length === inputs.cases.length + (inputs.rejectionCases?.length ?? 0) + 1 && receipt.records.every(item => item.outcome === 'passed') ? 'passed' : 'failed';
  receipt.runtime = { node: process.version };
} catch (error) {
  receipt.status = 'failed'; receipt.error = error.message; receipt.diagnostics = error.diagnostics ?? [];
} finally {
  receipt.finishedAt = new Date().toISOString();
  await writeJson('projection-receipt.json', receipt);
  console.log(JSON.stringify({ status: receipt.status, records: receipt.records.length, checks: receipt.records.reduce((sum, item) => sum + (item.checks?.length ?? 0), 0) }));
  if (receipt.status !== 'passed') process.exitCode = 1;
}
