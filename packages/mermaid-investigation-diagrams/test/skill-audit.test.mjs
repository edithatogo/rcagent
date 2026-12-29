import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { execFileSync, spawnSync } from 'node:child_process';
import { appendFileSync, cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync,
  linkSync, rmSync, statSync, symlinkSync, truncateSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { auditSource, executeGate, parseArguments, preservePrevious, runAudit,
  validateGateEvidence } from '../../../skills/mermaid-diagram-synthesizer/scripts/audit-implementations.mjs';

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

function linkDependencies(root) {
  const dependencies = path.join(repository, packagePath, 'node_modules');
  assert.ok(existsSync(dependencies), 'The installed package dependencies are required by this test');
  symlinkSync(dependencies, path.join(root, packagePath, 'node_modules'), 'junction');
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
  assert.equal(report.auditor.path, path.join(repository, skillPath, 'scripts/audit-implementations.mjs'));
  assert.equal(report.auditor.sha256, sha256(readFileSync(report.auditor.path)));
  assert.equal(report.auditor.target_sha256, report.auditor.sha256);
  assert.equal(report.auditor.matches_target, true);
  assert.equal(report.auditor.unchanged_on_disk, true);
  assert.equal(report.fresh_build.status, 'not_run');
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
  assert.equal(report.fresh_build.status, 'unavailable');
  assert.match(report.fresh_build.reason, /Installed dependency is unavailable/u);
  assert.equal(report.gates[0].status, 'not_run');
  assert.equal(report.gates[1].status, 'not_run');
  assert.equal(report.claims.requested_checks_passed, false);
});

test('a real failing TypeScript gate is retained with exact log hash and stops later checks', async t => {
  const root = fixture(t);
  linkDependencies(root);
  appendFileSync(path.join(root, packagePath, 'src/index.ts'), '\nexport const syntheticAuditTypeError: number = "invalid";\n');
  const output = path.join(root, 'audit-output');
  const report = await runAudit({ repo: root, output, execute: true });
  assert.equal(report.inventory.status, 'passed');
  assert.equal(report.fresh_build.status, 'failed');
  assert.notEqual(report.fresh_build.exit_code, 0);
  assert.equal(report.gates[0].status, 'not_run');
  assert.equal(report.gates[1].status, 'not_run');
  assert.equal(report.status, 'incomplete');
  assert.equal(report.claims.requested_checks_passed, false);
  const log = readFileSync(path.join(output, report.fresh_build.log.path));
  assert.equal(sha256(log), report.fresh_build.log.sha256);
  assert.match(log.toString(), /syntheticAuditTypeError|not assignable to type 'number'/u);
  assert.equal(report.source_unchanged, true);
  assert.equal(report.source_revision.scoped_dirty, true);
});

test('a successful non-emitting build cannot reuse stale dist as current-source evidence', async t => {
  const root = fixture(t);
  linkDependencies(root);
  const dist = path.join(root, packagePath, 'dist');
  cpSync(path.join(repository, packagePath, 'dist'), dist, { recursive: true });
  assert.equal(readFileSync(path.join(dist, 'index.js'), 'utf8').includes('syntheticNewSourceSentinel'), false);
  appendFileSync(path.join(root, packagePath, 'src/index.ts'), '\nexport const syntheticNewSourceSentinel = "current-source-only";\n');
  const filename = path.join(root, packagePath, 'tsconfig.json');
  const config = JSON.parse(readFileSync(filename, 'utf8'));
  config.compilerOptions.noEmit = true;
  writeFileSync(filename, JSON.stringify(config));
  const report = await runAudit({ repo: root, output: path.join(root, 'audit-output'), execute: true });
  assert.equal(report.inventory.status, 'passed');
  assert.equal(report.fresh_build.exit_code, 0);
  assert.equal(report.fresh_build.cleaned_dist, true);
  assert.equal(report.fresh_build.status, 'incomplete');
  assert.match(report.fresh_build.reason, /Fresh build did not emit required output/u);
  assert.equal(existsSync(path.join(dist, 'index.js')), false);
  assert.equal(report.claims.requested_checks_passed, false);
  assert.equal(report.status, 'incomplete');
  for (const gate of report.gates) assert.equal(gate.status, 'not_run');
});

test('fresh build requires outputs for every snapshotted source, including a newly excluded file', async t => {
  const root = fixture(t);
  linkDependencies(root);
  writeFileSync(path.join(root, packagePath, 'src/synthetic-omitted.ts'), 'export const syntheticOmitted = true;\n');
  const filename = path.join(root, packagePath, 'tsconfig.json');
  const config = JSON.parse(readFileSync(filename, 'utf8'));
  config.exclude = ['src/synthetic-omitted.ts'];
  writeFileSync(filename, JSON.stringify(config));
  const report = await runAudit({ repo: root, output: path.join(root, 'audit-output'), execute: true });
  assert.equal(report.fresh_build.exit_code, 0);
  assert.equal(report.fresh_build.status, 'incomplete');
  assert.match(report.fresh_build.reason, /did not emit required output .*synthetic-omitted\.js/u);
  assert.equal(report.status, 'incomplete');
  for (const gate of report.gates) assert.equal(gate.status, 'not_run');
});

test('a different-checkout inventory identifies the running auditor and refuses mismatched execution', async t => {
  const root = fixture(t);
  writeFileSync(path.join(root, skillPath, 'scripts/audit-implementations.mjs'), 'throw new Error("synthetic different auditor");\n');
  const inventory = await runAudit({ repo: root });
  assert.equal(inventory.status, 'inventory_only');
  assert.equal(inventory.auditor.sha256, sha256(readFileSync(inventory.auditor.path)));
  assert.notEqual(inventory.auditor.target_sha256, inventory.auditor.sha256);
  assert.equal(inventory.auditor.matches_target, false);
  const report = await runAudit({ repo: root, output: path.join(root, 'audit-output'), execute: true });
  assert.equal(report.fresh_build.status, 'unavailable');
  assert.match(report.fresh_build.reason, /Executing auditor must match/u);
  assert.equal(report.fresh_build.log, undefined);
  assert.equal(report.status, 'incomplete');
  for (const gate of report.gates) assert.equal(gate.status, 'not_run');
});

for (const name of ['dist', 'artifacts', 'test-results', 'playwright-report']) {
  test(`nested ${name} output symlinks are rejected before execution or outside sentinel writes`, async t => {
    const root = fixture(t);
    linkDependencies(root);
    const sentinel = path.join(root, 'outside-sentinel.svg');
    writeFileSync(sentinel, 'synthetic outside sentinel');
    const output = path.join(root, packagePath, name, 'nested');
    mkdirSync(output, { recursive: true });
    symlinkSync(sentinel, path.join(output, 'accimap.default.svg'));
    const report = await runAudit({ repo: root, output: path.join(root, 'audit-output'), execute: true });
    assert.equal(report.fresh_build.status, 'unavailable');
    assert.match(report.fresh_build.reason, /Symlink generated output/u);
    assert.equal(report.fresh_build.log, undefined);
    assert.equal(readFileSync(sentinel, 'utf8'), 'synthetic outside sentinel');
    assert.equal(report.status, 'incomplete');
    for (const gate of report.gates) assert.equal(gate.status, 'not_run');
  });
}

for (const kind of ['dangling_symlink', 'hardlink', 'fifo', 'depth_bound']) {
  test(`generated output preflight rejects ${kind} before launching a command`, async t => {
    const root = fixture(t);
    linkDependencies(root);
    const output = path.join(root, packagePath, 'artifacts');
    mkdirSync(output);
    const sentinel = path.join(root, 'outside-sentinel');
    writeFileSync(sentinel, 'synthetic outside sentinel');
    const destination = path.join(output, 'accimap.default.svg');
    if (kind === 'dangling_symlink') symlinkSync(path.join(root, 'absent'), destination);
    else if (kind === 'hardlink') linkSync(sentinel, destination);
    else if (kind === 'fifo') execFileSync('mkfifo', [destination], { timeout: 1000 });
    else mkdirSync(path.join(output, ...Array(33).fill('nested')), { recursive: true });
    const report = await runAudit({ repo: root, output: path.join(root, 'audit-output'), execute: true });
    assert.equal(report.fresh_build.status, 'unavailable');
    assert.match(report.fresh_build.reason, /Symlink generated output|regular file with one link|traversal exceeds/u);
    assert.equal(report.fresh_build.log, undefined);
    assert.equal(readFileSync(sentinel, 'utf8'), 'synthetic outside sentinel');
    for (const gate of report.gates) assert.equal(gate.status, 'not_run');
  });
}

for (const mode of ['timeout', 'output_limit']) {
  test(`command ${mode} stops an observed detached child retaining pipe descriptors`, async t => {
    const root = fixture(t);
    const output = path.join(root, 'audit-output');
    mkdirSync(output);
    const cli = path.join(root, 'synthetic-npm-cli.cjs');
    const pidFile = path.join(root, packagePath, 'synthetic-descendant.pid');
    writeFileSync(cli, `const {spawn} = require('node:child_process');
const {writeFileSync} = require('node:fs');
const child = spawn(process.execPath, ['-e', 'process.on("SIGTERM", () => {}); setInterval(() => {}, 1000)'], {detached: true, stdio: 'inherit'});
writeFileSync('synthetic-descendant.pid', String(child.pid));
${mode === 'output_limit' ? 'setTimeout(() => process.stdout.write(Buffer.alloc(17 * 1024 * 1024, "x")), 350);' : ''}
setInterval(() => {}, 1000);
`);
    const live = pid => {
      const result = spawnSync('/bin/ps', ['-p', String(pid), '-o', 'stat='], { encoding: 'utf8', timeout: 1000 });
      assert.equal(result.error, undefined);
      return result.status === 0 && !/^[ZX]/u.test(result.stdout.trim());
    };
    t.after(() => {
      if (existsSync(pidFile)) {
        const pid = Number(readFileSync(pidFile, 'utf8'));
        if (live(pid)) { try { process.kill(-pid, 'SIGKILL'); } catch { /* Already closed. */ } }
      }
    });
    const started = performance.now();
    const result = await executeGate({ id: 'fresh_build', script: 'build', timeout_ms: mode === 'timeout' ? 1000 : 5000 }, root, output, cli);
    const pid = Number(readFileSync(pidFile, 'utf8'));
    assert.equal(result.status, mode === 'timeout' ? 'timed_out' : 'output_limit');
    assert.equal(result.cleanup.status, 'passed');
    assert.equal(result.cleanup.pipes_drained, true);
    assert.ok(result.cleanup.observed_processes >= 2);
    assert.deepEqual(result.cleanup.remaining_pids, []);
    assert.equal(live(pid), false);
    assert.ok(performance.now() - started < 8000, 'Cleanup must settle without waiting for inherited pipes to close');
    assert.equal(result.log.sha256, sha256(readFileSync(path.join(output, result.log.path))));
    assert.equal(result.log.truncated, mode === 'output_limit');
  });
}

test('successful command drains its complete large final stdout before retaining the log', async t => {
  const root = fixture(t);
  const output = path.join(root, 'audit-output');
  mkdirSync(output);
  const cli = path.join(root, 'synthetic-npm-cli.cjs');
  writeFileSync(cli, 'process.stdout.write(Buffer.alloc(2 * 1024 * 1024, "x")); process.stdout.write("\\nSYNTHETIC_FINAL_SUMMARY\\n");\n');
  const result = await executeGate({ id: 'fresh_build', script: 'build', timeout_ms: 5000 }, root, output, cli);
  assert.equal(result.status, 'passed');
  assert.equal(result.cleanup.pipes_drained, true);
  const log = readFileSync(path.join(output, result.log.path));
  assert.equal(log.length, 2 * 1024 * 1024 + Buffer.byteLength('\nSYNTHETIC_FINAL_SUMMARY\n'));
  assert.ok(log.toString().endsWith('\nSYNTHETIC_FINAL_SUMMARY\n'));
  assert.equal(result.log.sha256, sha256(log));
});

function syntheticBrowserReceipt() {
  // Receipt-reader fixture only: these declared counts are not browser execution evidence.
  return Buffer.from(JSON.stringify({
    stats: { expected: 519, skipped: 0, unexpected: 0, flaky: 0 }, errors: [],
    suites: [{ title: 'Synthetic receipt validation fixture; no browser execution',
      specs: Array.from({ length: 519 }, (_, index) => ({ title: `synthetic case ${index}`, ok: true,
        tests: [{ projectName: ['chromium-wide','chromium-narrow','chromium-css-zoom-200'][index % 3],
          status: 'expected', results: [{ status: 'passed', attachments: index === 0
          ? [{ name: 'synthetic-padding', contentType: 'application/octet-stream', body: 'U1lOVEhFVElD'.repeat(786432) }]
          : [] }] }] })) }],
  }));
}

function browserReceiptFixture(t) {
  const root = fixture(t);
  const output = path.join(root, 'receipt-output');
  const filename = path.join(root, packagePath, 'artifacts/browser-results.json');
  mkdirSync(path.dirname(filename), { recursive: true });
  mkdirSync(output);
  return { root, output, filename };
}

test('browser report size: synthetic receipt over 8 MiB validates and retains exact bytes without execution', t => {
  const { root, output, filename } = browserReceiptFixture(t);
  const bytes = syntheticBrowserReceipt();
  assert.ok(bytes.length > 8 * 1024 * 1024 && bytes.length < 32 * 1024 * 1024);
  writeFileSync(filename, bytes);
  const evidence = validateGateEvidence(root, output, { id: 'browser_execution' });
  assert.deepEqual(evidence.counts, { expected: 519, skipped: 0, unexpected: 0, flaky: 0 });
  assert.equal(evidence.artifacts[0].bytes, bytes.length);
  assert.equal(evidence.artifacts[0].sha256, sha256(bytes));
  assert.deepEqual(readFileSync(path.join(output, 'browser-results.json')), bytes);
});

test('browser receipt rejects a partial matrix or hidden non-passing result even with good totals', t => {
  const { root, output, filename } = browserReceiptFixture(t);
  const report = JSON.parse(syntheticBrowserReceipt());
  const first = report.suites[0].specs[0].tests[0];
  first.results[0].attachments = [];
  const reject = () => {
    writeFileSync(filename, JSON.stringify(report));
    assert.throws(() => validateGateEvidence(root, output, { id: 'browser_execution' }), /173 passing cases/u);
  };
  first.projectName = 'chromium-narrow';
  reject();
  first.projectName = 'chromium-wide';
  first.results[0].status = 'failed';
  reject();
  first.results[0].status = 'passed';
  report.suites[0].specs.pop();
  reject();
});

test('browser report size: over 32 MiB rejects validation and preservation without removing the prior file', t => {
  const { root, output, filename } = browserReceiptFixture(t);
  writeFileSync(filename, '{}');
  truncateSync(filename, 32 * 1024 * 1024 + 1);
  assert.throws(() => validateGateEvidence(root, output, { id: 'browser_execution' }), /Invalid or oversized browser report/u);
  assert.throws(() => preservePrevious(root, output, { id: 'browser_execution' }), /Invalid or oversized browser report/u);
  assert.equal(statSync(filename).size, 32 * 1024 * 1024 + 1);
  assert.equal(existsSync(path.join(output, 'browser-results.json')), false);
  assert.equal(existsSync(path.join(output, 'previous-browser-results.json')), false);
});

test('browser report size: a large prior synthetic receipt is preserved and cannot count as new execution', t => {
  const { root, output, filename } = browserReceiptFixture(t);
  const bytes = syntheticBrowserReceipt();
  writeFileSync(filename, bytes);
  preservePrevious(root, output, { id: 'browser_execution' });
  assert.equal(existsSync(filename), false);
  assert.deepEqual(readFileSync(path.join(output, 'previous-browser-results.json')), bytes);
  assert.throws(() => validateGateEvidence(root, output, { id: 'browser_execution' }), /ENOENT/u);
});

test('browser report size: source files and other evidence retain the 8 MiB limit', t => {
  const { root, output } = browserReceiptFixture(t);
  const source = path.join(root, packagePath, 'docs/synthetic-oversized.md');
  writeFileSync(source, 'synthetic oversized source');
  truncateSync(source, 8 * 1024 * 1024 + 1);
  const inventory = auditSource(root);
  assert.equal(inventory.inventory.status, 'failed');
  assert.match(inventory.inventory.findings.join('\n'), /Invalid or oversized source file: .*synthetic-oversized\.md/u);
  const manifest = path.join(root, packagePath, 'artifacts/render-manifest.json');
  writeFileSync(manifest, '{}');
  truncateSync(manifest, 8 * 1024 * 1024 + 1);
  assert.throws(() => validateGateEvidence(root, output, { id: 'example_rendering' }), /Invalid or oversized source file/u);
  assert.throws(() => preservePrevious(root, output, { id: 'example_rendering' }), /Invalid or oversized source file/u);
  assert.equal(existsSync(manifest), true);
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
