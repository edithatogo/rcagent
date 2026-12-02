#!/usr/bin/env node
/** Audit rcagent's known external-diagram contract; inventory is not qualification. */
import { createHash } from 'node:crypto';
import { spawn, execFileSync } from 'node:child_process';
import { existsSync, lstatSync, mkdirSync, readFileSync, readdirSync, realpathSync,
  unlinkSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const PACKAGE = 'packages/mermaid-investigation-diagrams';
const SKILL = 'skills/mermaid-diagram-synthesizer';
const CATALOGUE = `${SKILL}/references/implementation-catalogue.json`;
const WORKFLOW = '.github/workflows/mermaid-diagrams.yml';
const IGNORED = new Set(['node_modules', 'dist', 'artifacts', 'test-results', 'playwright-report']);
const MAX_FILE = 8 * 1024 * 1024;
const MAX_TOTAL = 64 * 1024 * 1024;
const MAX_FILES = 4096;
const MAX_LOG = 16 * 1024 * 1024;
const EXPECTED = [
  ['bowtie', 169, 212], ['faulttree', 175, 213], ['eventtree', 176, 214],
  ['causalloop', 177, 215], ['xmrchart', 178, 216], ['fram', 179, 217],
  ['accimap', 139, 218], ['stamp', 174, 219], ['domainstorytelling', 180, 220],
  ['bpmn', 182, 221], ['swisscheese', 168, 222], ['seips', 167, 223],
];
const SCRIPTS = {
  build: 'tsc -p tsconfig.json',
  'test:coverage': "npm run build && node --experimental-test-coverage --test-coverage-include='dist/**/*.js' --test-coverage-lines=90 --test-coverage-branches=85 --test-coverage-functions=95 --test test/*.test.mjs",
  'check:browser': 'tsc --ignoreConfig --noEmit --strict --noUncheckedIndexedAccess --exactOptionalPropertyTypes --target ES2022 --module NodeNext --moduleResolution NodeNext scripts/browser-entry.ts',
  'render:examples': 'npm run build && node scripts/render-examples.mjs',
  'test:browser': 'playwright test',
};
const GATES = [
  { id: 'node_coverage', script: 'test:coverage', timeout_ms: 15 * 60_000 },
  { id: 'browser_types', script: 'check:browser', timeout_ms: 5 * 60_000 },
  { id: 'example_rendering', script: 'render:examples', timeout_ms: 10 * 60_000 },
  { id: 'browser_execution', script: 'test:browser', timeout_ms: 20 * 60_000 },
];
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const sorted = values => [...values].sort();
const equalSet = (left, right) => JSON.stringify(sorted(left)) === JSON.stringify(sorted(right));

function checkedPath(root, relative) {
  if (typeof relative !== 'string' || !relative || path.posix.isAbsolute(relative) ||
      relative.includes('\\') || relative.includes('\0') ||
      relative.split('/').some(part => !part || part === '.' || part === '..')) {
    throw new Error(`Invalid relative source path: ${String(relative)}`);
  }
  let current = root;
  for (const part of relative.split('/')) {
    current = path.join(current, part);
    const stat = lstatSync(current);
    if (stat.isSymbolicLink()) throw new Error(`Symlink source is not admitted: ${relative}`);
  }
  return current;
}

function readSource(root, relative) {
  const filename = checkedPath(root, relative);
  const stat = lstatSync(filename);
  if (!stat.isFile() || stat.size > MAX_FILE) throw new Error(`Invalid or oversized source file: ${relative}`);
  const bytes = readFileSync(filename);
  if (!bytes.length) throw new Error(`Empty source file: ${relative}`);
  return bytes;
}

function collectSource(root, errors) {
  const files = [];
  let total = 0;
  const visit = relative => {
    if (total > MAX_TOTAL || files.length >= MAX_FILES) return;
    try {
      const filename = checkedPath(root, relative);
      if (lstatSync(filename).isDirectory()) {
        for (const entry of readdirSync(filename).sort()) {
          if (IGNORED.has(entry) && (relative === PACKAGE || relative === SKILL)) continue;
          visit(`${relative}/${entry}`);
        }
      } else {
        const bytes = readSource(root, relative);
        total += bytes.length;
        if (total > MAX_TOTAL) throw new Error('Audit source inventory exceeds 64 MiB');
        files.push({ path: relative, bytes: bytes.length, sha256: hash(bytes) });
        if (files.length === MAX_FILES) throw new Error('Audit source inventory reached the 4096-file bound');
      }
    } catch (error) { errors.push(String(error.message)); }
  };
  for (const relative of [PACKAGE, SKILL, WORKFLOW]) visit(relative);
  files.sort((left, right) => left.path.localeCompare(right.path, 'en'));
  return { sha256: hash(JSON.stringify(files)), files, total_bytes: total };
}

function gitIdentity(root) {
  const run = args => execFileSync('git', ['-C', root, ...args],
    { encoding: 'utf8', timeout: 10_000, maxBuffer: 4 * 1024 * 1024, stdio: ['ignore', 'pipe', 'pipe'] }).trim();
  try {
    if (realpathSync(run(['rev-parse', '--show-toplevel'])) !== root) throw new Error('Repository root is not the Git worktree root');
    const commit = run(['rev-parse', 'HEAD']);
    if (!/^[a-f0-9]{40,64}$/u.test(commit)) throw new Error('Invalid Git commit identity');
    const status = run(['status', '--porcelain=v1', '--untracked-files=all', '--', PACKAGE, SKILL, WORKFLOW]);
    return { commit, scoped_dirty: Boolean(status), scoped_status: status.split('\n').filter(Boolean), error: null };
  } catch (error) {
    return { commit: null, scoped_dirty: null, scoped_status: [], error: `Git identity unavailable: ${error.message}` };
  }
}

function arrayNames(source, variable, quoted = false) {
  const pattern = new RegExp(`export const ${variable} = \\[([^\\]]*)\\]`, 'u');
  const match = source.match(pattern);
  if (!match) throw new Error(`Unsupported or missing ${variable} declaration`);
  return match[1].split(',').map(item => item.trim()).filter(Boolean).map(item => {
    const parsed = item.match(quoted ? /^['"]([a-z]+)['"]$/u : /^([a-z]+)$/u);
    if (!parsed) throw new Error(`Unsupported ${variable} entry: ${item}`);
    return parsed[1];
  });
}

/** Collect source evidence only. File presence never asserts executable behaviour. */
export function auditSource(repository) {
  const root = realpathSync(repository);
  const errors = [];
  const source = collectSource(root, errors);
  const git = gitIdentity(root);
  if (git.error) errors.push(git.error);
  let catalogue;
  let packageJson;
  let lock;
  const types = [];
  try {
    catalogue = JSON.parse(readSource(root, CATALOGUE));
    if (catalogue.schema_version !== 1 || catalogue.repository !== 'edithatogo/rcagent' ||
        catalogue.package_directory !== PACKAGE || !Array.isArray(catalogue.diagrams) ||
        catalogue.diagrams.length !== EXPECTED.length) throw new Error('Catalogue must declare the complete twelve-type rcagent profile');
    if (!equalSet(Object.keys(catalogue), ['schema_version', 'repository', 'package_directory', 'delivery_references', 'diagrams']) ||
        JSON.stringify(catalogue.delivery_references) !== JSON.stringify({ foundation_pr: 211, qualification_pr: 224,
          receiving_commit: 'b941289b0e9f291f16676f1cae2754565a513f6c',
          verification: 'historical_references_only; the offline audit does not query GitHub' })) {
      throw new Error('Catalogue metadata or historical reference identity differs from the reviewed profile');
    }
    if (!equalSet(catalogue.diagrams.map(row => row?.kind), EXPECTED.map(row => row[0]))) {
      throw new Error('Catalogue kinds are missing, duplicated or unexpected');
    }
    const index = readSource(root, `${PACKAGE}/src/index.ts`).toString();
    const model = readSource(root, `${PACKAGE}/src/model.ts`).toString();
    const kinds = EXPECTED.map(row => row[0]);
    if (!equalSet(arrayNames(index, 'investigationDiagrams'), kinds)) throw new Error('Public registry differs from the complete twelve-type profile');
    if (!equalSet(arrayNames(model, 'KINDS', true), kinds)) throw new Error('Model kinds differ from the complete twelve-type profile');
    const examples = readdirSync(checkedPath(root, `${PACKAGE}/examples`)).filter(name => name.endsWith('.mmd'));
    if (!equalSet(examples, kinds.map(kind => `${kind}.mmd`))) throw new Error('Example inventory differs from the complete twelve-type profile');
    for (const [kind, issue, pr] of EXPECTED) {
      const row = catalogue.diagrams.find(candidate => candidate.kind === kind);
      const expected = {
        kind, keyword: `${kind}-beta`, registration_id: `rcagent-${kind}`,
        issue_url: `https://github.com/edithatogo/rcagent/issues/${issue}`,
        implementation_pr_url: `https://github.com/edithatogo/rcagent/pull/${pr}`,
        definition: `src/${kind === 'bpmn' ? 'bpmn/index' : kind}.ts`,
        renderer: `src/${kind === 'bpmn' ? 'bpmn/renderer' : `renderers/${kind}`}.ts`,
        test: `test/${kind}.test.mjs`, example: `examples/${kind}.mmd`, documentation: `docs/${kind}.md`,
      };
      const typeErrors = [];
      const pathHashes = {};
      for (const [field, expectedValue] of Object.entries(expected)) {
        if (row[field] !== expectedValue) typeErrors.push(`${kind}: catalogue ${field} differs from the reviewed profile`);
      }
      if (!equalSet(Object.keys(row), Object.keys(expected))) typeErrors.push(`${kind}: unexpected catalogue fields`);
      for (const field of ['definition', 'renderer', 'test', 'example', 'documentation']) {
        try {
          // Validate the declared path as well as the independent expected binding.
          const bytes = readSource(root, `${PACKAGE}/${row[field]}`);
          pathHashes[field] = { path: `${PACKAGE}/${row[field]}`, sha256: hash(bytes) };
          const content = bytes.toString();
          if (field === 'definition' && !content.includes(`export const ${kind} = externalDiagram('${kind}',`)) {
            typeErrors.push(`${kind}: missing external-diagram definition`);
          }
          if (field === 'example') {
            const header = content.split(/\r?\n/u).map(line => line.trim()).find(line => line && !line.startsWith('%%'));
            if (header?.split(/\s+/u)[0] !== expected.keyword) typeErrors.push(`${kind}: example keyword mismatch`);
          }
          if (field === 'test' && !/\btest\s*\(/u.test(content)) typeErrors.push(`${kind}: no test declarations found`);
        } catch (error) { typeErrors.push(`${kind}: ${error.message}`); }
      }
      const exported = new RegExp(`export\\s*\\{[^}]*\\b${kind}\\b[^}]*\\}\\s*from\\s*['"]\\./${kind === 'bpmn' ? 'bpmn/index' : kind}\\.js['"]`, 'u');
      if (!exported.test(index)) typeErrors.push(`${kind}: missing public export`);
      errors.push(...typeErrors);
      types.push({ kind, keyword: expected.keyword, registration_id: expected.registration_id,
        issue_url: expected.issue_url, implementation_pr_url: expected.implementation_pr_url,
        inventory: typeErrors.length ? 'failed' : 'present', path_hashes: pathHashes,
        execution: 'not_run', findings: typeErrors });
    }
    packageJson = JSON.parse(readSource(root, `${PACKAGE}/package.json`));
    lock = JSON.parse(readSource(root, `${PACKAGE}/package-lock.json`));
    if (packageJson.name !== '@rcagent/mermaid-investigation-diagrams' || packageJson.private !== true || lock.lockfileVersion !== 3) {
      errors.push('Unsupported package identity or lockfile format');
    }
    for (const section of ['dependencies', 'devDependencies', 'peerDependencies']) {
      const entries = value => JSON.stringify(Object.entries(value ?? {}).sort(([a], [b]) => a.localeCompare(b)));
      if (entries(packageJson[section]) !== entries(lock.packages?.['']?.[section])) errors.push(`Package/lock mismatch: ${section}`);
    }
    for (const [name, value] of Object.entries(SCRIPTS)) {
      if (packageJson.scripts?.[name] !== value) errors.push(`Existing gate script changed or is missing: ${name}`);
    }
    for (const file of [`${SKILL}/SKILL.md`, `${PACKAGE}/src/parser.ts`, `${PACKAGE}/src/integration.ts`,
      `${PACKAGE}/src/standalone.ts`, `${PACKAGE}/test/examples.test.mjs`, `${PACKAGE}/test/native-reuse.test.mjs`,
      `${PACKAGE}/test/browser/diagrams.spec.mjs`, `${PACKAGE}/playwright.config.mjs`, WORKFLOW]) readSource(root, file);
  } catch (error) { errors.push(`Inventory validation: ${error.message}`); }
  return { root, git, source, inventory: { status: errors.length ? 'failed' : 'passed',
    expected_types: EXPECTED.length, observed_types: types.length, types, findings: [...new Set(errors)] },
    declared_versions: { node: process.version, mermaid: packageJson?.devDependencies?.mermaid ?? null,
      typescript: packageJson?.devDependencies?.typescript ?? null, playwright: packageJson?.devDependencies?.['@playwright/test'] ?? null },
    lock };
}

function prepareOutput(root, output) {
  const directory = path.resolve(output);
  const relative = path.relative(root, directory).split(path.sep).join('/');
  if (directory === root || relative === PACKAGE || relative.startsWith(`${SKILL}/`) || relative === SKILL ||
      relative.startsWith('.github/') ||
      (relative.startsWith(`${PACKAGE}/`) && !relative.startsWith(`${PACKAGE}/artifacts/`))) {
    throw new Error('Audit output must not overwrite an audited source directory');
  }
  let current = path.parse(directory).root;
  for (const part of directory.slice(current.length).split(path.sep).filter(Boolean)) {
    current = path.join(current, part);
    if (existsSync(current) && lstatSync(current).isSymbolicLink()) throw new Error('Audit output must not traverse symlinks');
  }
  mkdirSync(directory, { recursive: true });
  if (readdirSync(directory).length) throw new Error('Audit output must be a new or empty directory; retain earlier receipts');
  return directory;
}

function npmCli() {
  const nodeDirectory = path.dirname(process.execPath);
  const candidates = [process.env.npm_execpath,
    path.join(nodeDirectory, '../lib/node_modules/npm/bin/npm-cli.js'),
    path.join(nodeDirectory, 'node_modules/npm/bin/npm-cli.js'), path.join(nodeDirectory, 'npm')];
  for (const candidate of candidates) {
    if (candidate && existsSync(candidate)) {
      const resolved = realpathSync(candidate);
      if (path.basename(resolved) === 'npm-cli.js' && lstatSync(resolved).isFile()) return resolved;
    }
  }
  throw new Error('Installed npm CLI is unavailable; this auditor does not install dependencies');
}

function installedVersions(root, lock) {
  const versions = {};
  for (const name of ['mermaid', 'typescript', '@playwright/test', 'jsdom', 'esbuild', 'chevrotain']) {
    const filename = path.join(root, PACKAGE, 'node_modules', name, 'package.json');
    if (!existsSync(filename)) throw new Error(`Installed dependency is unavailable: ${name}; run the reviewed npm ci separately`);
    const version = JSON.parse(readFileSync(filename, 'utf8')).version;
    if (version !== lock.packages?.[`node_modules/${name}`]?.version) throw new Error(`Installed dependency/lock version mismatch: ${name}`);
    versions[name] = version;
  }
  return versions;
}

function checkGeneratedDirectories(root) {
  for (const name of ['dist', 'artifacts', 'test-results', 'playwright-report']) {
    const relative = `${PACKAGE}/${name}`;
    if (existsSync(path.join(root, relative))) {
      const filename = checkedPath(root, relative);
      if (!lstatSync(filename).isDirectory()) throw new Error(`Generated output is not a directory: ${relative}`);
    }
  }
}

async function executeGate(gate, root, directory, cli) {
  const argv = [cli, '--offline', '--ignore-scripts', 'run', gate.script];
  const chunks = [];
  let bytes = 0;
  let exceeded = false;
  let timedOut = false;
  const startedAt = new Date().toISOString();
  const result = await new Promise(resolve => {
    const child = spawn(process.execPath, argv, { cwd: path.join(root, PACKAGE), shell: false,
      detached: process.platform !== 'win32', stdio: ['ignore', 'pipe', 'pipe'],
      env: { ...process.env, npm_config_offline: 'true', npm_config_ignore_scripts: 'true', npm_config_audit: 'false', npm_config_fund: 'false', NO_COLOR: '1' } });
    const stop = () => {
      try {
        if (process.platform !== 'win32' && child.pid) process.kill(-child.pid, 'SIGKILL');
        else child.kill('SIGKILL');
      } catch { /* The process may already have closed. */ }
    };
    const timer = setTimeout(() => { timedOut = true; stop(); }, gate.timeout_ms);
    const append = chunk => {
      bytes += chunk.length;
      if (bytes > MAX_LOG) { exceeded = true; stop(); return; }
      chunks.push(chunk);
    };
    child.stdout.on('data', append);
    child.stderr.on('data', append);
    child.on('error', error => { clearTimeout(timer); resolve({ exit_code: null, signal: null, error: error.message }); });
    child.on('close', (exit_code, signal) => { clearTimeout(timer); resolve({ exit_code, signal, error: null }); });
  });
  const log = Buffer.concat(chunks);
  const filename = `${gate.id}.log`;
  writeFileSync(path.join(directory, filename), log, { flag: 'wx' });
  return { id: gate.id, script: gate.script, requested: true,
    status: timedOut ? 'timed_out' : exceeded ? 'output_limit' : result.error ? 'unavailable' : result.exit_code === 0 ? 'passed' : 'failed',
    command: [process.execPath, ...argv], cwd: PACKAGE, started_at: startedAt, finished_at: new Date().toISOString(),
    ...result, timeout_ms: gate.timeout_ms, log: { path: filename, bytes: log.length, sha256: hash(log), truncated: exceeded } };
}

function preservePrevious(root, directory, gate) {
  const name = gate.id === 'example_rendering' ? 'render-manifest.json' : gate.id === 'browser_execution' ? 'browser-results.json' : null;
  if (!name) return;
  const relative = `${PACKAGE}/artifacts/${name}`;
  const filename = path.join(root, relative);
  if (existsSync(filename)) {
    const bytes = readSource(root, relative); // Reject links and oversized/non-file artefacts before replacing.
    writeFileSync(path.join(directory, `previous-${name}`), bytes, { flag: 'wx' });
    unlinkSync(filename);
  }
}

function retainEvidence(root, directory, relative, destination) {
  const bytes = readSource(root, relative);
  writeFileSync(path.join(directory, destination), bytes, { flag: 'wx' });
  return { path: destination, bytes: bytes.length, sha256: hash(bytes) };
}

function validateGateEvidence(root, directory, gate) {
  if (gate.id === 'node_coverage') {
    const log = readFileSync(path.join(directory, gate.log.path), 'utf8');
    const count = label => {
      const matches = [...log.matchAll(new RegExp(`^[#ℹ] ${label} (\\d+)\\s*$`, 'gmu'))];
      return matches.length ? Number(matches.at(-1)[1]) : null;
    };
    const counts = Object.fromEntries(['tests', 'pass', 'fail', 'cancelled', 'skipped', 'todo'].map(label => [label, count(label)]));
    if (!(counts.tests > 0) || counts.pass !== counts.tests ||
        ['fail', 'cancelled', 'skipped', 'todo'].some(label => counts[label] !== 0)) {
      throw new Error('Coverage command lacks a complete passing Node test summary');
    }
    return { counts, coverage_policy: 'existing command-enforced 90% lines / 85% branches / 95% functions' };
  }
  if (gate.id === 'example_rendering') {
    const relative = `${PACKAGE}/artifacts/render-manifest.json`;
    const manifest = JSON.parse(readSource(root, relative));
    const expected = EXPECTED.flatMap(([kind]) => ['default', 'dark'].map(theme => `${kind}:${theme}`));
    if (!Array.isArray(manifest.renders) || !equalSet(manifest.renders.map(row => `${row.source?.replace(/\.mmd$/u, '')}:${row.theme}`), expected) ||
        manifest.browserQualification !== false) throw new Error('Example render receipt lacks the complete 24-render matrix');
    const artifacts = [];
    for (const row of manifest.renders) {
      const kind = row.source.replace(/\.mmd$/u, '');
      if (row.svg !== `${kind}.${row.theme}.svg` || row.diagramType !== `rcagent-${kind}` ||
          row.actualMermaidRender !== true || row.geometryMocks !== false ||
          hash(readSource(root, `${PACKAGE}/examples/${row.source}`)) !== row.source_sha256 ||
          hash(readSource(root, `${PACKAGE}/artifacts/${row.svg}`)) !== row.svg_sha256) {
        throw new Error('Example render receipt identity or content hash mismatch');
      }
      artifacts.push(retainEvidence(root, directory, `${PACKAGE}/artifacts/${row.svg}`, `render-${row.svg}`));
    }
    artifacts.push(retainEvidence(root, directory, relative, 'render-manifest.json'));
    return { renders: manifest.renders.length, browser_qualification: false, artifacts };
  }
  if (gate.id === 'browser_execution') {
    const relative = `${PACKAGE}/artifacts/browser-results.json`;
    const report = JSON.parse(readSource(root, relative));
    const stats = report.stats;
    if (stats?.expected !== 84 || stats.unexpected !== 0 || stats.skipped !== 0 || stats.flaky !== 0 ||
        (report.errors?.length ?? 0) !== 0 || !Array.isArray(report.suites) || !report.suites.length) {
      throw new Error('Browser receipt must contain 84 expected cases and zero failed, skipped or flaky cases');
    }
    return { counts: stats, presentation: 'Chromium wide/narrow/200% CSS presentation; not native browser zoom',
      artifacts: [retainEvidence(root, directory, relative, 'browser-results.json')],
      attachment_limit: 'Detailed Playwright attachments remain in package/test-results or the hosted workflow artifact; this audit retains the JSON report.' };
  }
  return { command_exit_verified: true };
}

export async function runAudit({ repo, output = null, execute = false, browser = false }) {
  if (browser && !execute) throw new Error('--browser requires --execute');
  if (execute && !output) throw new Error('--execute requires --output to retain command evidence');
  if (execute && process.platform === 'win32') {
    throw new Error('Executed audit requires POSIX process-tree termination; Windows supports source inventory only');
  }
  const before = auditSource(repo);
  const directory = output ? prepareOutput(before.root, output) : null;
  const report = { schema_version: 1, audited_at: new Date().toISOString(), repository: 'edithatogo/rcagent',
    scope: 'rcagent external-diagram source inventory and explicitly requested local engineering checks',
    source_revision: before.git, source_snapshot: before.source, declared_versions: before.declared_versions,
    inventory: before.inventory, installed_versions: null,
    gates: GATES.map(gate => ({ id: gate.id, script: gate.script,
      requested: execute && (gate.id !== 'browser_execution' || browser), status: 'not_run', reason: 'Not requested' })),
    claims: { structural_inventory_complete: before.inventory.status === 'passed', requested_checks_passed: false,
      clinical_qualification: false, canonical_integration_verified: false, upstream_acceptance_verified: false,
      release_or_deployment_verified: false, github_receiving_verified: false, general_diagram_qualification: false },
    limitations: [
      'Inventory checks structural presence and bindings; they do not prove method semantics or rendering correctness.',
      'The offline audit does not query GitHub, upstream acceptance, clinical approval or deployment.',
      'Execution reuses existing synthetic tests and their finite scope; a pass does not qualify all possible inputs.',
      'npm offline mode prevents dependency fetching; this is not network sandboxing. The browser harness uses local loopback.',
      'Installed dependency versions are compared with the lock; this is not a full node_modules integrity verification.',
    ], findings: [] };
  let stopped = before.inventory.status !== 'passed';
  let cli;
  if (execute && !stopped) {
    try {
      cli = npmCli();
      report.installed_versions = installedVersions(before.root, before.lock);
      checkGeneratedDirectories(before.root);
    }
    catch (error) {
      report.gates[0] = { ...report.gates[0], status: 'unavailable', reason: error.message };
      stopped = true;
    }
  }
  for (let index = 0; index < GATES.length; index++) {
    const gate = GATES[index];
    if (!report.gates[index].requested) continue;
    if (stopped) {
      if (report.gates[index].status === 'not_run') report.gates[index].reason = 'Inventory, prerequisite or earlier requested gate did not pass';
      continue;
    }
    try {
      preservePrevious(before.root, directory, gate);
      const result = await executeGate(gate, before.root, directory, cli);
      report.gates[index] = result;
      if (result.status === 'passed') {
        try { result.evidence = validateGateEvidence(before.root, directory, result); }
        catch (error) { result.status = 'incomplete'; result.reason = error.message; }
      }
      stopped = result.status !== 'passed';
    } catch (error) {
      report.gates[index] = { ...report.gates[index], status: 'incomplete', reason: error.message };
      stopped = true;
    }
  }
  const after = auditSource(before.root);
  report.source_unchanged = before.source.sha256 === after.source.sha256 && before.git.commit === after.git.commit;
  if (!report.source_unchanged || after.inventory.status !== 'passed') report.findings.push('Audited source changed or became incomplete during the audit');
  for (const gate of report.gates) {
    if (gate.log && hash(readFileSync(path.join(directory, gate.log.path))) !== gate.log.sha256) report.findings.push(`Command log integrity failed: ${gate.id}`);
  }
  const requested = report.gates.filter(gate => gate.requested);
  for (const type of report.inventory.types) {
    type.execution = report.gates[0].status === 'passed' ? 'included_in_passed_common_suite' : 'not_established';
    type.example_rendering = report.gates[2].status;
    type.browser_execution = report.gates[3].status;
  }
  report.claims.requested_checks_passed = execute && requested.length > 0 && requested.every(gate => gate.status === 'passed') &&
    before.inventory.status === 'passed' && report.source_unchanged && !report.findings.length;
  report.status = before.inventory.status === 'passed' && report.source_unchanged && !report.findings.length &&
    (!execute || report.claims.requested_checks_passed) ? (execute ? 'requested_checks_passed' : 'inventory_only') : 'incomplete';
  if (directory) writeFileSync(path.join(directory, 'audit-report.json'), JSON.stringify(report, null, 2) + '\n', { flag: 'wx' });
  return report;
}

export function parseArguments(argv) {
  const options = { repo: path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..'), output: null, execute: false, browser: false };
  const seen = new Set();
  for (let index = 0; index < argv.length; index++) {
    const argument = argv[index];
    if (seen.has(argument)) throw new Error(`Repeated option: ${argument}`);
    seen.add(argument);
    if (argument === '--execute') options.execute = true;
    else if (argument === '--browser') options.browser = true;
    else if (argument === '--repo' || argument === '--output') {
      const value = argv[++index];
      if (!value || value.startsWith('--')) throw new Error(`Missing value for ${argument}`);
      options[argument.slice(2)] = value;
    } else throw new Error(`Unknown option: ${argument}`);
  }
  return options;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    const report = await runAudit(parseArguments(process.argv.slice(2)));
    process.stdout.write(JSON.stringify(report, null, 2) + '\n');
    if (report.status === 'incomplete') process.exitCode = 1;
  } catch (error) {
    process.stderr.write(`Diagram audit failed: ${error.message}\n`);
    process.exitCode = 2;
  }
}
