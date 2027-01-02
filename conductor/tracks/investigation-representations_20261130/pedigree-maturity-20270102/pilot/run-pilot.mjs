import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { dirname, resolve, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const [packageArgument, outputArgument] = process.argv.slice(2);
if (!packageArgument || !outputArgument) throw new Error('Usage: node run-pilot.mjs PACKAGE_DIRECTORY FRESH_OUTPUT_DIRECTORY');
const packageRoot = resolve(packageArgument);
const outputRoot = resolve(outputArgument);
const fixtureRoot = dirname(fileURLToPath(import.meta.url));
const api = await import(pathToFileURL(join(packageRoot, 'src/index.mjs')).href);
const inputBytes = await readFile(join(fixtureRoot, 'simple_trio.ped'));
const input = inputBytes.toString('utf8');
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const gitBlob = bytes => createHash('sha1').update(`blob ${bytes.length}\0`).update(bytes).digest('hex');
assert.equal(gitBlob(inputBytes), 'e4af712e7c4342f6784d50360e548f72ce75ee36');
const checks = [];
const check = (name, fn) => { fn(); checks.push({ name, status: 'passed' }); };
const imported = api.importPedigree(input, { format: 'plink-fam', dataClassification: 'synthetic' });
const document = imported.document;

check('three_people_two_genetic_edges_no_inferred_union', () => {
  assert.equal(document.persons.length, 3);
  assert.equal(document.parentages.length, 2);
  assert.equal(document.unions.length, 0);
});
check('independent_parent_and_affectedness_expectations', () => {
  assert.deepEqual(document.parentages.map(p => [p.parentId, p.childId, p.kind, p.role]),
    [['P1', 'P3', 'genetic', 'paternal'], ['P2', 'P3', 'genetic', 'maternal']]);
  assert.deepEqual(document.persons.map(p => p.findings[0].status), ['absent', 'absent', 'present']);
});
check('external_identifiers_and_sex_preserved_in_mapping', () => {
  assert.deepEqual(imported.mappings.externalIds, { P1: 'father', P2: 'mother', P3: 'child' });
  assert.deepEqual(imported.mappings.sexByPerson, { P1: 'male', P2: 'female', P3: 'female' });
  assert.deepEqual(imported.mappings.familyIds, { P1: 'FAM1', P2: 'FAM1', P3: 'FAM1' });
});
check('no_gender_assigned_sex_or_display_inference', () => {
  assert.deepEqual(document.persons.map(p => p.displaySymbol), ['diamond', 'diamond', 'diamond']);
  assert.ok(document.persons.every(p => !Object.hasOwn(p, 'gender') && !Object.hasOwn(p, 'sexAssignedAtBirth')));
});
check('canonical_round_trip', () => {
  assert.deepEqual(api.deserializePedigree(api.serializePedigree(document)), document);
});
check('loss_acknowledgement_required', () => {
  assert.throws(() => api.exportPedigree(document, { format: 'plink-fam', ...imported.mappings }),
    e => e instanceof api.PedigreeInterchangeError && e.diagnostics.some(d => d.code === 'FIELD_NOT_REPRESENTED'));
});
const exported = api.exportPedigree(document, { format: 'plink-fam', ...imported.mappings, allowLoss: true });
check('six_column_round_trip_exact_with_explicit_mappings', () => assert.equal(exported.data, input));
const svg = api.renderPedigree(document, { id: 'synthetic-trio-pilot' });
check('direct_svg_three_people_and_determinism', () => {
  assert.equal((svg.match(/class="pedigree-person"/gu) ?? []).length, 3);
  assert.equal(api.renderPedigree(document, { id: 'synthetic-trio-pilot' }), svg);
});

const sourceFiles = ['package.json', 'package-lock.json', 'src/index.mjs', 'src/interchange.mjs', 'src/renderer.mjs', 'src/layout.mjs', 'src/pedigree.mjs'];
const sourceHashes = {};
for (const file of sourceFiles) sourceHashes[file] = sha256(await readFile(join(packageRoot, file)));
const receipt = {
  schema_version: 1, date: '2027-01-02', scope: 'one_external_synthetic_development_fixture',
  qualification: 'not_held_out_E3_E4_completion_not_clinical_validation',
  package_version: JSON.parse(await readFile(join(packageRoot, 'package.json'), 'utf8')).version,
  runtime: { node: process.version, platform: process.platform, arch: process.arch },
  source_hashes: sourceHashes, input_sha256: sha256(inputBytes), input_git_blob: gitBlob(inputBytes),
  external_fixture_commit: '3254662e3a0e8b05751e736911ad50a76d54848c',
  cases: 1, assertion_groups: checks.length, checks,
  importer_losses: imported.losses, exporter_losses: exported.losses,
  output_sha256: sha256(svg),
  boundaries: ['No pypedigree code executed.', 'No browser or image-to-image correctness test.',
    'Reference PNG is comparator output, not a gold oracle.',
    'Neutral imported glyphs intentionally differ from the reference sex-coded glyphs.',
    'SVG includes canonical source and is not an image-only agent input.',
    'No human observations; no complete comparative, analytical or agent study.'],
};
await mkdir(outputRoot);
await writeFile(join(outputRoot, 'imported.canonical.json'), api.serializePedigree(document), { flag: 'wx' });
await writeFile(join(outputRoot, 'round-trip.fam'), exported.data, { flag: 'wx' });
await writeFile(join(outputRoot, 'rcagent-trio.svg'), svg, { flag: 'wx' });
await writeFile(join(outputRoot, 'receipt.json'), JSON.stringify(receipt, null, 2) + '\n', { flag: 'wx' });
process.stdout.write(JSON.stringify({ status: 'passed', cases: 1, assertion_groups: checks.length,
  output: outputRoot, source_identity: 'actual_file_hashes_in_receipt' }) + '\n');
