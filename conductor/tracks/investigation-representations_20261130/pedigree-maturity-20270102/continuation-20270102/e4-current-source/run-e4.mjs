// Original synthetic development qualification; no recruited participants or clinical records.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdir, readFile, writeFile, readdir } from 'node:fs/promises';
import { dirname, resolve, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createKinship2Request, acceptKinship2Result } from '../../../../../../packages/mermaid-clinical-diagrams/src/analysis-kinship2.mjs';
import { runSyntheticGenomicsExample } from './synthetic-genomics.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const packageRoot = resolve(here, '../../../../../../packages/mermaid-clinical-diagrams');
const args = process.argv.slice(2);
const flags = new Map();
for (let i = 0; i < args.length; i += 2) {
  if (!['--r', '--output', '--engine-artifact', '--python'].includes(args[i]) || !args[i + 1] || flags.has(args[i])) throw new Error('Use --r EXECUTABLE --output FRESH_DIRECTORY --engine-artifact TARBALL [--python EXECUTABLE]');
  flags.set(args[i], args[i + 1]);
}
for (const key of ['--r', '--output', '--engine-artifact']) if (!flags.has(key)) throw new Error(`Required ${key}`);
const output = resolve(flags.get('--output'));
if (output === packageRoot || output.startsWith(packageRoot + '/')) throw new Error('Write qualification output outside the source tree, then archive it after execution.');
const sha256 = data => createHash('sha256').update(data).digest('hex');
const engineArtifact = await readFile(resolve(flags.get('--engine-artifact')));
const engineSha = '85b628c95b8b077e8ff329e5b84d7bc7ab48063f5f0f3da3300b886ab90aea4e';
assert.equal(sha256(engineArtifact), engineSha, 'The unchanged CRAN 1.9.6.2 archive must match its separately registered digest.');
await mkdir(output); // Refuse to replace a previous run, including a failed one.
const emit = async (path, value) => writeFile(resolve(output, path), typeof value === 'string' ? value : JSON.stringify(value, null, 2) + '\n');
async function filesBelow(path) {
  const paths = [];
  for (const entry of await readdir(resolve(packageRoot, path), { withFileTypes: true })) {
    const child = path + '/' + entry.name;
    if (entry.isDirectory()) paths.push(...await filesBelow(child));
    else if (entry.isFile()) paths.push(child);
    else throw new Error('Source identity requires ordinary files: ' + child);
  }
  return paths;
}
const sourcePaths = [...await filesBelow('src'), ...await filesBelow('schema'), 'index.d.ts', 'package.json', 'package-lock.json',
  ...['run-e4.mjs', 'synthetic-genomics.mjs', 'numerical-cases.json', 'numerical-oracle.py', 'kinship2-harness.R', 'freeze.json', 'freeze-amendments.md', 'current-source-amendment.json'].map(p => relative(packageRoot, resolve(here, p))), 'qualification/standards-interchange/notation-contract.json'];
const sourceIdentity = async () => Promise.all(sourcePaths.sort().map(async path => {
  const bytes = await readFile(resolve(packageRoot, path)); return { path, bytes: bytes.length, sha256: sha256(bytes) };
}));
const sourceFiles = await sourceIdentity();
const startedAt = new Date().toISOString();
const commit = execFileSync('git', ['rev-parse', 'HEAD'], { cwd: packageRoot, encoding: 'utf8' }).trim();
const dirty = execFileSync('git', ['status', '--porcelain', '--', packageRoot], { cwd: packageRoot, encoding: 'utf8' }).trim();
const caseOutcomes = [];
let processFailure = null;
let oracle;
let genomics;
try {
  const execution = spawnSync(flags.get('--python') ?? 'python3', [resolve(here, 'numerical-oracle.py')], { encoding: 'utf8', timeout: 60_000, maxBuffer: 4 * 1024 * 1024 });
  await emit('independent-oracle.stdout.json', execution.stdout ?? ''); await emit('independent-oracle.stderr.txt', execution.stderr ?? '');
  assert.equal(execution.status, 0, `Independent oracle failed: ${execution.error ?? execution.stderr}`);
  oracle = JSON.parse(execution.stdout);
  const frozen = JSON.parse(await readFile(resolve(here, 'numerical-cases.json'), 'utf8'));
  assert.equal(oracle.cases.length, 7); assert.equal(frozen.cases.length, oracle.cases.length);
  const requests = new Map();
  for (const entry of frozen.cases) {
    const fresh = oracle.cases.find(c => c.case === entry.case);
    const { engineSex, ...independent } = entry;
    assert.deepEqual(independent, fresh, 'Retained expected values must match the independent exact enumerator, including literal rational checks.');
    const document = { schemaVersion: '0.3.0', kind: 'pedigree', notationProfile: 'nsgc-pedigree-2008-2022-2025corr', dataClassification: 'synthetic',
      id: 'FAMILY_' + entry.case, title: '[Original synthetic numerical family]', sources: [{ id: 'ORACLE_SOURCE', kind: 'synthetic-fixture', label: '[Explicit synthetic analytical inputs]' }],
      persons: entry.ids.map(id => ({ id, label: '[' + id + ']', displaySymbol: 'diamond', sourceRefs: ['ORACLE_SOURCE'] })), unions: [],
      parentages: Object.entries(entry.parents).flatMap(([child, parents]) => parents ? parents.map((parent, i) => ({ id: 'EDGE_' + child + '_' + i,
        kind: 'genetic', parentId: parent, childId: child, role: i === 0 ? 'paternal' : 'maternal', certainty: 'reported', sourceRefs: ['ORACLE_SOURCE'] })) : []) };
    const mzGroups = new Map();
    for (const [alias, primary] of Object.entries(entry.mz_aliases)) mzGroups.set(primary, [...(mzGroups.get(primary) ?? [primary]), alias]);
    if (mzGroups.size) document.multipleBirths = [...mzGroups].map(([primary, memberIds]) => ({ id: 'MZ_' + primary, memberIds, zygosity: 'monozygotic', sourceRefs: ['ORACLE_SOURCE'] }));
    const options = { inheritance: 'diploid-autosomal', founderAssumption: 'unrelated-noninbred', sexByPerson: engineSex };
    const before = structuredClone(document);
    const request = createKinship2Request(document, options);
    assert.deepEqual(document, before);
    requests.set(entry.case, { document, options, request, entry });
    await mkdir(resolve(output, entry.case));
    await emit(entry.case + '/canonical-source.json', document); await emit(entry.case + '/production-request.json', request);
    await emit(entry.case + '/request-identity.txt', request.requestIdentity);
    await emit(entry.case + '/people.tsv', 'id\tpaternal\tmaternal\tengine_sex\n' + request.rows.map(row => [row.id, row.father ?? '', row.mother ?? '', row.sex].join('\t')).join('\n') + '\n');
    await emit(entry.case + '/twins.tsv', 'id1\tid2\tcode\n' + request.relation.map(row => [row.id1, row.id2, row.code].join('\t')).join('\n') + (request.relation.length ? '\n' : ''));
    const order = request.ids.map(id => entry.ids.indexOf(id));
    await emit(entry.case + '/expected-phi.csv', request.ids.join(',') + '\n' + order.map(i => order.map(j => entry.phi[i][j]).join(',')).join('\n') + '\n');
  }
  await emit('case-index.tsv', 'case\n' + frozen.cases.map(c => c.case).join('\n') + '\n');
  const freshLibrary = resolve(output, 'engine-library'); await mkdir(freshLibrary);
  const install = spawnSync(flags.get('--r'), ['CMD', 'INSTALL', '--library=' + freshLibrary, resolve(flags.get('--engine-artifact'))], { encoding: 'utf8', timeout: 60_000, maxBuffer: 4 * 1024 * 1024 });
  await emit('engine-install.stdout.txt', install.stdout ?? ''); await emit('engine-install.stderr.txt', install.stderr ?? '');
  assert.equal(install.status, 0, `Unchanged comparator archive failed installation: ${install.error ?? install.stderr}`);
  const installedBefore = await installationManifest(freshLibrary);
  const engine = spawnSync(flags.get('--r'), ['--vanilla', '--slave', '-f', resolve(here, 'kinship2-harness.R'), '--args', output], {
    env: { ...process.env, R_LIBS_USER: freshLibrary + (process.env.R_LIBS_USER ? ':' + process.env.R_LIBS_USER : '') },
    encoding: 'utf8', timeout: 60_000, maxBuffer: 4 * 1024 * 1024 });
  await emit('engine.stdout.txt', engine.stdout ?? ''); await emit('engine.stderr.txt', engine.stderr ?? '');
  const installedAfter = await installationManifest(freshLibrary);
  await emit('engine-installation-manifest.json', { archiveSha256: engineSha, files: installedBefore, unchanged: JSON.stringify(installedBefore) === JSON.stringify(installedAfter),
    retention: 'Installed GPL runtime is not copied into the Apache package or evidence tree. Recreate it from the identified archive and retained install command/log.' });
  assert.deepEqual(installedAfter, installedBefore, 'Loaded installation must remain unchanged during execution.');
  if (engine.status !== 0) {
    const lines = (await readFile(resolve(output, 'outcomes.tsv'), 'utf8')).trim().split(/\r?\n/u).slice(1);
    for (const line of lines) { const [caseId, status, , message, warnings] = line.split('\t'); caseOutcomes.push({ case: caseId, status, message, warnings }); }
    throw new Error(`External comparator failed: ${engine.error ?? engine.stderr}`);
  }
  for (const [caseId, { document, options, request, entry }] of requests) {
    try {
      const lines = (await readFile(resolve(output, caseId, 'observed-phi.csv'), 'utf8')).trim().split(/\r?\n/u);
      const ids = lines.shift().split(',').map(s => s.replaceAll('"', ''));
      const kinship = lines.map(line => line.split(',').map(Number));
      const requestIdentity = await readFile(resolve(output, caseId, 'returned-request-identity.txt'), 'utf8');
      const accepted = acceptKinship2Result(document, options, { requestIdentity, ids, kinship, engine: { name: 'kinship2', version: '1.9.6.2', source: 'sha256:' + engineSha } });
      assert.deepEqual(accepted.ids, request.ids);
      let maximumAbsoluteError = 0;
      for (const [i, id] of accepted.ids.entries()) {
        const sourceI = entry.ids.indexOf(id);
        assert.ok(Math.abs(accepted.inbreeding[i] - rational(entry.F_exact[sourceI])) <= 1e-12);
        for (const [j, other] of accepted.ids.entries()) {
          const sourceJ = entry.ids.indexOf(other);
          const error = Math.abs(accepted.kinship[i][j] - rational(entry.phi_exact[sourceI][sourceJ]));
          maximumAbsoluteError = Math.max(maximumAbsoluteError, error); assert.ok(error <= 1e-12);
          assert.ok(Math.abs(accepted.additiveRelationship[i][j] - rational(entry.A_exact[sourceI][sourceJ])) <= 1e-12);
        }
      }
      await emit(caseId + '/accepted-result.json', accepted);
      caseOutcomes.push({ case: caseId, status: 'pass', cells: accepted.ids.length ** 2, maximumAbsoluteError });
    } catch (error) { caseOutcomes.push({ case: caseId, status: 'fail', message: String(error) }); }
  }
  genomics = await runSyntheticGenomicsExample(resolve(output, 'synthetic-genomics'));
} catch (error) { processFailure = String(error); }
const sourceUnchanged = JSON.stringify(sourceFiles) === JSON.stringify(await sourceIdentity());
if (!sourceUnchanged) processFailure = [processFailure, 'Source changed during qualification'].filter(Boolean).join('; ');
const artifacts = [];
async function collect(path) {
  for (const entry of (await readdir(path, { withFileTypes: true })).sort((a, b) => a.name.localeCompare(b.name, 'en'))) {
    if (path === output && entry.name === 'engine-library') continue;
    const full = resolve(path, entry.name);
    if (entry.isDirectory()) await collect(full);
    else { const bytes = await readFile(full); artifacts.push({ path: relative(output, full), bytes: bytes.length, sha256: sha256(bytes) }); }
  }
}
await collect(output);
const success = !processFailure && caseOutcomes.length === 7 && caseOutcomes.every(c => c.status === 'pass') && genomics?.status === 'pass';
const receipt = { schemaVersion: 1, task: 'CM01.10', evidence: 'E4-development-qualification', dataClassification: 'original-synthetic',
  startedAt, finishedAt: new Date().toISOString(), source: { commit, dirty: Boolean(dirty), files: sourceFiles, unchanged: sourceUnchanged },
  execution: { kind: 'local', node: process.version, rInterface: 'external-process', engine: 'kinship2', engineVersion: '1.9.6.2',
    installation: 'Fresh unchanged archive installation in output/engine-library; loaded path asserted by the R harness; before/after file hashes retained in engine-installation-manifest.json.',
    artifactSha256: engineSha, artifactBytes: engineArtifact.length, originalDevelopmentPin: '4fd94a14fd334a375788974d8cee6e5b86c923fb', originalPinOutcome: 'unchanged-install-parse-failure-retained' },
  absoluteTolerance: 1e-12, cases: caseOutcomes, cellsChecked: caseOutcomes.filter(c => c.status === 'pass').reduce((n, c) => n + c.cells, 0),
  transmissionConfigurations: oracle?.transmission_configurations_enumerated ?? 0, genomics: genomics ?? null,
  outcome: success ? 'pass' : 'fail', processFailure, artifacts,
  limits: ['Original synthetic development cases, not a held-out scientific E4 experiment.', 'No clinical accuracy, whole-standard conformance or 1.0 readiness claim.', 'No genotype-estimated kinship or inverse pedigree reconstruction.', 'One eventual publication combines E1–E5.'] };
await emit('receipt.json', receipt);
console.log(JSON.stringify({ output, outcome: receipt.outcome, cases: caseOutcomes.length, cells: receipt.cellsChecked, genomics: genomics?.status, processFailure }, null, 2));
process.exitCode = success ? 0 : 1;
function rational(text) { const [numerator, denominator = '1'] = text.split('/'); return Number(numerator) / Number(denominator); }
async function installationManifest(root, current = root) {
  const files = [];
  for (const entry of (await readdir(current, { withFileTypes: true })).sort((a, b) => a.name.localeCompare(b.name, 'en'))) {
    const path = resolve(current, entry.name);
    if (entry.isDirectory()) files.push(...await installationManifest(root, path));
    else if (entry.isFile()) { const bytes = await readFile(path); files.push({ path: relative(root, path), bytes: bytes.length, sha256: sha256(bytes) }); }
    else throw new Error('Installed comparator identity requires ordinary files.');
  }
  return files;
}
