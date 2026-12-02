import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { execFileSync, spawnSync } from 'node:child_process';
import { appendFileSync, cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync,
  rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { auditSource, parseArguments, runAudit } from '../../../skills/mermaid-diagram-synthesizer/scripts/audit-implementations.mjs';

const repository = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');
const packagePath = 'packages/mermaid-investigation-diagrams';
const skillPath = 'skills/mermaid-diagram-synthesizer';
const cataloguePath = `${skillPath}/references/implementation-catalogue.json`;
const ignored = new Set(['node_modules', 'dist', 'artifacts', 'test-results', 'playwright-report']);
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');

function fixture(t) {
  const directory = mkdtempSync(path.join(tmpdir(), 'rcagent-skill-audit-'));
  t.after(() => rmSync(directory, { recursive: true, force: true }));
  for (const relative of [packagePath, skillPath, '.github/workflows/mermaid-diagrams.yml']) {
    const from = path.join(repository, relative);
    const to = path.join(directory, relative);
    mkdirSync(path.dirname(to), { recursive: true });
    cpSync(from, to, { recursive: true, filter: entry => !ignored.has(path.basename(entry)) });
  }
  execFileSync('git', ['init', '--quiet', directory]);
  execFileSync('git', ['-C', directory, 'add', '.']);
  execFileSync('git', ['-C', directory, '-c', 'user.name=Synthetic Audit Test',
    '-c', 'user.email=synthetic@example.invalid', 'commit', '--quiet', '-m', 'Synthetic audit fixture']);
  return directory;
}

function changeCatalogue(root, mutate) {
  const filename = path.join(root, cataloguePath);
  const catalogue = JSON.parse(readFileSync(filename, 'utf8'));
  mutate(catalogue);
  writeFileSync(filename, JSON.stringify(catalogue));
}

test('source-only audit binds every type without claiming test, browser, merge or clinical qualification', async t => {
  const root = fixture(t);
  const output = path.join(root, 'audit-output');
  const report = await runAudit({ repo: root, output });
  assert.equal(report.status, 'inventory_only');
  assert.equal(report.inventory.status, 'passed');
  assert.equal(report.inventory.observed_types, 12);
  assert.equal(new Set(report.inventory.types.map(row => row.kind)).size, 12);
  assert.equal(report.source_revision.scoped_dirty, false);
  assert.equal(report.source_unchanged, true);
  assert.ok(report.source_snapshot.files.some(file => file.path === `${packagePath}/package-lock.json`));
  assert.ok(report.source_snapshot.files.some(file => file.path === '.github/workflows/mermaid-diagrams.yml'));
  assert.ok(report.source_snapshot.files.some(file => file.path === cataloguePath));
  for (const gate of report.gates) assert.equal(gate.status, 'not_run');
  for (const [name, value] of Object.entries(report.claims)) {
    if (name !== 'structural_inventory_complete') assert.equal(value, false, name);
  }
  assert.deepEqual(JSON.parse(readFileSync(path.join(output, 'audit-report.json'), 'utf8')), report);
});

for (const [name, mutate] of [
  ['empty catalogue', catalogue => { catalogue.diagrams = []; }],
  ['omitted type', catalogue => { catalogue.diagrams.pop(); }],
  ['duplicate type', catalogue => { catalogue.diagrams[1] = catalogue.diagrams[0]; }],
  ['wrong issue binding', catalogue => { catalogue.diagrams[0].issue_url = 'https://github.com/edithatogo/rcagent/issues/170'; }],
  ['wrong PR binding', catalogue => { catalogue.diagrams[0].implementation_pr_url = 'https://github.com/edithatogo/rcagent/pull/213'; }],
  ['wrong historical commit', catalogue => { catalogue.delivery_references.receiving_commit = 'a'.repeat(40); }],
  ['unrecognised metadata', catalogue => { catalogue.approved = true; }],
  ['path traversal', catalogue => { catalogue.diagrams[0].definition = '../../outside.ts'; }],
  ['unexpected catalogue field', catalogue => { catalogue.diagrams[0].qualified = true; }],
]) test(`audit rejects ${name}`, t => {
  const root = fixture(t);
  changeCatalogue(root, mutate);
  const result = auditSource(root);
  assert.equal(result.inventory.status, 'failed');
  assert.ok(result.inventory.findings.length > 0);
});

for (const [name, relative, change, pattern] of [
  ['missing catalogue', cataloguePath, null, /ENOENT/u],
  ['malformed catalogue', cataloguePath, '{', /Inventory validation/u],
  ['missing renderer', `${packagePath}/src/renderers/bowtie.ts`, null, /bowtie.*ENOENT/u],
  ['missing test', `${packagePath}/test/bowtie.test.mjs`, null, /bowtie.*ENOENT/u],
  ['empty test', `${packagePath}/test/bowtie.test.mjs`, '', /Empty source file/u],
  ['test without cases', `${packagePath}/test/bowtie.test.mjs`, 'export const placeholder = true;\n', /no test declarations/u],
  ['wrong example keyword', `${packagePath}/examples/bowtie.mmd`, 'flowchart TD\n A --> B\n', /example keyword mismatch/u],
  ['empty documentation', `${packagePath}/docs/bowtie.md`, '', /Empty source file/u],
]) test(`audit rejects ${name}`, t => {
  const root = fixture(t);
  const filename = path.join(root, relative);
  if (change === null) rmSync(filename); else writeFileSync(filename, change);
  const result = auditSource(root);
  assert.equal(result.inventory.status, 'failed');
  assert.match(result.inventory.findings.join('\n'), pattern);
});

test('audit detects registry and model drift independently from the catalogue', t => {
  const root = fixture(t);
  const filename = path.join(root, packagePath, 'src/index.ts');
  const original = readFileSync(filename, 'utf8');
  writeFileSync(filename, original.replace('investigationDiagrams = [bowtie,', 'investigationDiagrams = ['));
  assert.match(auditSource(root).inventory.findings.join('\n'), /Public registry differs/u);
  writeFileSync(filename, original);
  const model = path.join(root, packagePath, 'src/model.ts');
  writeFileSync(model, readFileSync(model, 'utf8').replace("'faulttree', 'eventtree'", "'faulttree', 'faulttree'"));
  assert.match(auditSource(root).inventory.findings.join('\n'), /Model kinds differ/u);
});

test('audit rejects removed public exports and changed external definition identity', t => {
  const root = fixture(t);
  const index = path.join(root, packagePath, 'src/index.ts');
  const original = readFileSync(index, 'utf8');
  writeFileSync(index, original.replace("export { bowtie, parseBowtie, validateBowtie } from './bowtie.js';", ''));
  assert.match(auditSource(root).inventory.findings.join('\n'), /missing public export/u);
  writeFileSync(index, original);
  const definition = path.join(root, packagePath, 'src/bowtie.ts');
  writeFileSync(definition, readFileSync(definition, 'utf8').replace("externalDiagram('bowtie',", "externalDiagram('faulttree',"));
  assert.match(auditSource(root).inventory.findings.join('\n'), /missing external-diagram definition/u);
});

test('audit rejects symlinked source even when its target exists', t => {
  const root = fixture(t);
  const filename = path.join(root, packagePath, 'src/bowtie.ts');
  rmSync(filename);
  symlinkSync(path.join(repository, packagePath, 'src/bowtie.ts'), filename);
  assert.match(auditSource(root).inventory.findings.join('\n'), /Symlink source is not admitted/u);
});

test('audit refuses replaced gate commands instead of executing arbitrary package scripts', async t => {
  const root = fixture(t);
  const filename = path.join(root, packagePath, 'package.json');
  const packageJson = JSON.parse(readFileSync(filename, 'utf8'));
  packageJson.scripts['test:coverage'] = 'node -e "process.exit(0)"';
  writeFileSync(filename, JSON.stringify(packageJson));
  const report = await runAudit({ repo: root, output: path.join(root, 'audit-output'), execute: true });
  assert.equal(report.status, 'incomplete');
  assert.match(report.inventory.findings.join('\n'), /Existing gate script changed/u);
  for (const gate of report.gates) assert.equal(gate.status, 'not_run');
  assert.equal(report.claims.requested_checks_passed, false);
});

test('a requested audit with absent dependencies records unavailable and never a pass', async t => {
  const root = fixture(t);
  const report = await runAudit({ repo: root, output: path.join(root, 'audit-output'), execute: true });
  assert.equal(report.inventory.status, 'passed');
  assert.equal(report.status, 'incomplete');
  assert.equal(report.gates[0].status, 'unavailable');
  assert.match(report.gates[0].reason, /Installed dependency is unavailable/u);
  assert.equal(report.gates[1].status, 'not_run');
  assert.equal(report.claims.requested_checks_passed, false);
});

test('a real failing TypeScript gate is retained with exact log hash and stops later checks', async t => {
  const root = fixture(t);
  const dependencies = path.join(repository, packagePath, 'node_modules');
  assert.ok(existsSync(dependencies), 'The installed package dependencies are required by this test');
  symlinkSync(dependencies, path.join(root, packagePath, 'node_modules'), 'junction');
  appendFileSync(path.join(root, packagePath, 'src/index.ts'), '\nexport const syntheticAuditTypeError: number = "invalid";\n');
  const output = path.join(root, 'audit-output');
  const report = await runAudit({ repo: root, output, execute: true });
  assert.equal(report.inventory.status, 'passed');
  assert.equal(report.gates[0].status, 'failed');
  assert.notEqual(report.gates[0].exit_code, 0);
  assert.equal(report.gates[1].status, 'not_run');
  assert.equal(report.status, 'incomplete');
  assert.equal(report.claims.requested_checks_passed, false);
  const log = readFileSync(path.join(output, report.gates[0].log.path));
  assert.equal(sha256(log), report.gates[0].log.sha256);
  assert.match(log.toString(), /syntheticAuditTypeError|not assignable to type 'number'/u);
  assert.equal(report.source_unchanged, true);
  assert.equal(report.source_revision.scoped_dirty, true);
});

test('source content hash changes for an uncommitted edit even with unchanged Git HEAD', t => {
  const root = fixture(t);
  const before = auditSource(root);
  appendFileSync(path.join(root, packagePath, 'src/bowtie.ts'), '\n// synthetic audit identity probe\n');
  const after = auditSource(root);
  assert.equal(after.git.commit, before.git.commit);
  assert.notEqual(after.source.sha256, before.source.sha256);
  assert.equal(after.git.scoped_dirty, true);
  const source = after.source.files.find(file => file.path === `${packagePath}/src/bowtie.ts`);
  assert.equal(source.sha256, sha256(readFileSync(path.join(root, source.path))));
});

test('CLI rejects ambiguous options, omitted evidence output and browser without execution', async t => {
  const root = fixture(t);
  assert.throws(() => parseArguments(['--execute', '--execute']), /Repeated option/u);
  assert.throws(() => parseArguments(['--repo']), /Missing value/u);
  assert.throws(() => parseArguments(['--command', 'anything']), /Unknown option/u);
  await assert.rejects(runAudit({ repo: root, browser: true }), /requires --execute/u);
  await assert.rejects(runAudit({ repo: root, execute: true }), /requires --output/u);
  await assert.rejects(runAudit({ repo: root, output: path.join(root, packagePath, 'src') }), /must not overwrite/u);
  const output = path.join(root, 'audit-output');
  await runAudit({ repo: root, output });
  await assert.rejects(runAudit({ repo: root, output }), /new or empty directory/u);
});

test('the CLI returns nonzero for an incomplete inventory', t => {
  const root = fixture(t);
  rmSync(path.join(root, packagePath, 'test/bowtie.test.mjs'));
  const result = spawnSync(process.execPath, [path.join(repository, skillPath, 'scripts/audit-implementations.mjs'), '--repo', root],
    { encoding: 'utf8', timeout: 30_000 });
  assert.equal(result.status, 1);
  assert.equal(JSON.parse(result.stdout).status, 'incomplete');
});

test('executed audit rejects Windows before creating output or launching a gate', async t => {
  const root = fixture(t);
  const output = path.join(root, 'audit-output');
  const original = Object.getOwnPropertyDescriptor(process, 'platform');
  try {
    Object.defineProperty(process, 'platform', { value: 'win32' });
    await assert.rejects(runAudit({ repo: root, output, execute: true }), /requires POSIX process-tree termination/u);
    assert.equal(existsSync(output), false);
  } finally {
    Object.defineProperty(process, 'platform', original);
  }
  assert.equal(auditSource(root).inventory.status, 'passed');
});
