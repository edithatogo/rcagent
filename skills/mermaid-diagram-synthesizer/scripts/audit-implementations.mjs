#!/usr/bin/env node
/** Audit rcagent's known external-diagram contract; inventory is not qualification. */
import { createHash } from 'node:crypto';
import { spawn, execFileSync } from 'node:child_process';
import { existsSync, lstatSync, mkdirSync, readFileSync, readdirSync, realpathSync,
  opendirSync, rmSync, unlinkSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { inventoryDomainProfiles } from './domain-profile-inventory.mjs';

const PACKAGE = 'packages/mermaid-investigation-diagrams';
const BROWSER_REPORT = `${PACKAGE}/artifacts/browser-results.json`;
const SKILL = 'skills/mermaid-diagram-synthesizer';
const CATALOGUE = `${SKILL}/references/implementation-catalogue.json`;
const DOMAIN_PROFILES = `${SKILL}/references/domain-profiles.json`;
const AUDITOR = `${SKILL}/scripts/audit-implementations.mjs`;
const PROFILE_INVENTORY = `${SKILL}/scripts/domain-profile-inventory.mjs`;
const PROFILE_CONTRACT = `${SKILL}/references/domain-profile-contract.md`;
const RUNNING_AUDITOR_PATH = realpathSync(fileURLToPath(import.meta.url));
const RUNNING_AUDITOR_HASH = createHash('sha256').update(readFileSync(RUNNING_AUDITOR_PATH)).digest('hex');
const RUNNING_PROFILE_PATH = realpathSync(fileURLToPath(new URL('./domain-profile-inventory.mjs', import.meta.url)));
const RUNNING_PROFILE_HASH = createHash('sha256').update(readFileSync(RUNNING_PROFILE_PATH)).digest('hex');
const WORKFLOW = '.github/workflows/mermaid-diagrams.yml';
const IGNORED = new Set(['node_modules', 'dist', 'artifacts', 'test-results', 'playwright-report']);
const MAX_FILE = 8 * 1024 * 1024;
const MAX_BROWSER_REPORT = 32 * 1024 * 1024;
const MAX_TOTAL = 64 * 1024 * 1024;
const MAX_FILES = 4096;
const MAX_LOG = 16 * 1024 * 1024;
const MAX_OUTPUT_ENTRIES = 8192;
const MAX_OUTPUT_DEPTH = 32;
const PROCESS_POLL_MS = 100;
const CLEANUP_GRACE_MS = 500;
const CLEANUP_LIMIT_MS = 3000;
const PIPE_DRAIN_MS = 1000;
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
const FRESH_BUILD = { id: 'fresh_build', script: 'build', timeout_ms: 5 * 60_000 };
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

function readBoundedFile(root, relative, maximum, description) {
  const filename = checkedPath(root, relative);
  const stat = lstatSync(filename);
  if (!stat.isFile() || stat.size > maximum) throw new Error(`Invalid or oversized ${description}: ${relative}`);
  const bytes = readFileSync(filename);
  if (!bytes.length) throw new Error(`Empty ${description}: ${relative}`);
  return bytes;
}

function readSource(root, relative) {
  return readBoundedFile(root, relative, MAX_FILE, 'source file');
}

function readEvidence(root, relative) {
  return relative === BROWSER_REPORT
    ? readBoundedFile(root, relative, MAX_BROWSER_REPORT, 'browser report')
    : readSource(root, relative);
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

function profileInventory(root, source) {
  try {
    const profileFiles = [DOMAIN_PROFILES, PROFILE_INVENTORY, PROFILE_CONTRACT];
    const declaresProfiles = source.files.some(file => profileFiles.includes(file.path)) ||
      readSource(root, AUDITOR).toString().includes('domain-profile-inventory.mjs');
    if (!declaresProfiles) {
      return { status: 'not_applicable', scope: 'planning_metadata_only',
        reason: 'Historical target checkout does not declare the domain-profile inventory',
        programme_reference_verification: 'navigation_only', observed_profiles: 0, profiles: [],
        execution: 'not_run', domain_acceptance: 'not_established', findings: [],
        catalogue_path: DOMAIN_PROFILES, catalogue_sha256: null };
    }
    readSource(root, PROFILE_INVENTORY);
    readSource(root, PROFILE_CONTRACT);
    const bytes = readSource(root, DOMAIN_PROFILES);
    return { ...inventoryDomainProfiles(JSON.parse(bytes)),
      catalogue_path: DOMAIN_PROFILES, catalogue_sha256: hash(bytes) };
  } catch (error) {
    return { ...inventoryDomainProfiles(null), catalogue_path: DOMAIN_PROFILES,
      catalogue_sha256: null, findings: [`Domain-profile inventory: ${error.message}`] };
  }
}

const profileInventoryComplete = inventory => ['passed', 'not_applicable'].includes(inventory.status);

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
  return { root, git, source, profile_inventory: profileInventory(root, source), inventory: { status: errors.length ? 'failed' : 'passed',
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
  let entries = 0;
  const visit = (filename, relative, depth) => {
    if (++entries > MAX_OUTPUT_ENTRIES || depth > MAX_OUTPUT_DEPTH) {
      throw new Error('Generated output traversal exceeds the 8192-entry or 32-level bound');
    }
    const stat = lstatSync(filename);
    if (stat.isSymbolicLink()) throw new Error(`Symlink generated output is not admitted: ${relative}`);
    if (stat.isDirectory()) {
      const directory = opendirSync(filename);
      try {
        for (let entry; (entry = directory.readSync()) !== null;) {
          visit(path.join(filename, entry.name), `${relative}/${entry.name}`, depth + 1);
        }
      } finally { directory.closeSync(); }
    } else if (!stat.isFile() || stat.nlink !== 1) {
      throw new Error(`Generated output must be a regular file with one link: ${relative}`);
    }
  };
  for (const name of ['dist', 'artifacts', 'test-results', 'playwright-report']) {
    const relative = `${PACKAGE}/${name}`;
    if (lstatSync(path.join(root, relative), { throwIfNoEntry: false })) {
      const filename = checkedPath(root, relative);
      if (!lstatSync(filename).isDirectory()) throw new Error(`Generated output is not a directory: ${relative}`);
      visit(filename, relative, 0);
    }
  }
  return { inspected_entries: entries, entry_limit: MAX_OUTPUT_ENTRIES, depth_limit: MAX_OUTPUT_DEPTH };
}

function buildEvidence(root, source) {
  checkGeneratedDirectories(root);
  const sources = source.files.filter(file => file.path.startsWith(`${PACKAGE}/src/`) &&
    file.path.endsWith('.ts') && !file.path.endsWith('.d.ts'));
  if (!sources.length) throw new Error('Fresh build has no snapshotted TypeScript sources');
  const files = sources.flatMap(sourceFile => ['.js', '.d.ts'].map(extension => {
    const relative = sourceFile.path.replace(`${PACKAGE}/src/`, `${PACKAGE}/dist/`).replace(/\.ts$/u, extension);
    try {
      const bytes = readSource(root, relative);
      return { source: sourceFile.path, source_sha256: sourceFile.sha256, path: relative, sha256: hash(bytes), bytes: bytes.length };
    } catch (error) { throw new Error(`Fresh build did not emit required output ${relative}: ${error.message}`); }
  }));
  return { source_files: sources.length, emitted_files: files.length, sha256: hash(JSON.stringify(files)), files };
}

function auditorIdentity(source) {
  const target = source.files.find(file => file.path === AUDITOR);
  const profileTarget = source.files.find(file => file.path === PROFILE_INVENTORY);
  let unchanged = false;
  let profileUnchanged = false;
  try { unchanged = hash(readFileSync(RUNNING_AUDITOR_PATH)) === RUNNING_AUDITOR_HASH; } catch { /* Report an unavailable running file. */ }
  try { profileUnchanged = hash(readFileSync(RUNNING_PROFILE_PATH)) === RUNNING_PROFILE_HASH; } catch { /* Report an unavailable helper. */ }
  const profileMatches = profileTarget?.sha256 === RUNNING_PROFILE_HASH;
  return { path: RUNNING_AUDITOR_PATH, sha256: RUNNING_AUDITOR_HASH, target_path: AUDITOR,
    target_sha256: target?.sha256 ?? null, matches_target: target?.sha256 === RUNNING_AUDITOR_HASH && profileMatches,
    unchanged_on_disk: unchanged && profileUnchanged,
    support_modules: [{ path: RUNNING_PROFILE_PATH, sha256: RUNNING_PROFILE_HASH,
      target_path: PROFILE_INVENTORY, target_sha256: profileTarget?.sha256 ?? null,
      matches_target: profileMatches, unchanged_on_disk: profileUnchanged }] };
}

function processTable() {
  const output = execFileSync('/bin/ps', ['-axo', 'pid=,ppid=,pgid=,lstart=,stat='],
    { encoding: 'utf8', timeout: 1000, maxBuffer: 1024 * 1024, env: { ...process.env, LC_ALL: 'C' },
      stdio: ['ignore', 'pipe', 'pipe'] });
  const rows = output.trim().split('\n');
  if (rows.length > MAX_FILES) throw new Error('Process supervision exceeds the 4096-process bound');
  const table = new Map();
  for (const row of rows) {
    const match = row.match(/^\s*(\d+)\s+(\d+)\s+(\d+)\s+([A-Za-z]{3}\s+[A-Za-z]{3}\s+\d+\s+\d{2}:\d{2}:\d{2}\s+\d{4})\s+(\S+)\s*$/u);
    if (!match) throw new Error('Unsupported POSIX process-table output');
    table.set(Number(match[1]), { pid: Number(match[1]), parent: Number(match[2]), group: Number(match[3]),
      birth: match[4].replace(/\s+/gu, ' '), live: !/^[ZX]/u.test(match[5]) });
  }
  return table;
}

/** Fixed npm gates only; the optional shorter timeout supports focused cleanup regressions. */
export async function executeGate(gate, root, directory, cli) {
  const known = [FRESH_BUILD, ...GATES].find(candidate => candidate.id === gate.id && candidate.script === gate.script);
  if (!known || !Number.isInteger(gate.timeout_ms) || gate.timeout_ms < 1 || gate.timeout_ms > known.timeout_ms) {
    throw new Error('Unknown gate or unbounded command timeout');
  }
  processTable(); // Fail before launch when bounded POSIX observation is unavailable.
  const argv = [cli, '--offline', '--ignore-scripts', 'run', gate.script];
  const chunks = [];
  let bytes = 0;
  let exceeded = false;
  let timedOut = false;
  const startedAt = new Date().toISOString();
  const result = await new Promise(resolve => {
    const child = spawn(process.execPath, argv, { cwd: path.join(root, PACKAGE), shell: false,
      detached: true, stdio: ['ignore', 'pipe', 'pipe'],
      env: { ...process.env, npm_config_offline: 'true', npm_config_ignore_scripts: 'true', npm_config_audit: 'false', npm_config_fund: 'false', NO_COLOR: '1' } });
    const observed = new Map();
    const errors = [];
    let stopping = false;
    let exitCode = null;
    let exitSignal = null;
    let spawnError = null;
    let closed = false;
    let resolveClosed;
    const closeEvent = new Promise(done => { resolveClosed = done; });
    const observe = () => {
      const table = processTable();
      const rootProcess = table.get(child.pid);
      if (rootProcess && !observed.has(child.pid)) observed.set(child.pid, rootProcess.birth);
      let changed;
      do {
        changed = false;
        for (const current of table.values()) {
          const parent = table.get(current.parent);
          if (observed.get(current.pid) !== current.birth && parent && observed.get(parent.pid) === parent.birth) {
            if (observed.size >= MAX_FILES) throw new Error('Observed descendants exceed the 4096-process bound');
            observed.set(current.pid, current.birth);
            changed = true;
          }
        }
      } while (changed);
      return [...table.values()].filter(current => current.live && observed.get(current.pid) === current.birth);
    };
    const signal = (live, name) => {
      for (const current of live) {
        try { process.kill(current.group === current.pid ? -current.pid : current.pid, name); }
        catch (error) { if (error.code !== 'ESRCH') errors.push(`Signal ${name}: ${error.message}`); }
      }
    };
    const stop = async () => {
      if (stopping) return;
      stopping = true;
      clearTimeout(timer);
      clearInterval(monitor);
      const start = performance.now();
      let remaining = [];
      let verified = false;
      do {
        try {
          remaining = observe();
          if (!remaining.length) { verified = true; break; }
          signal(remaining, performance.now() - start < CLEANUP_GRACE_MS ? 'SIGTERM' : 'SIGKILL');
        } catch (error) { errors.push(`Process observation: ${error.message}`); }
        await new Promise(done => setTimeout(done, PROCESS_POLL_MS));
      } while (performance.now() - start < CLEANUP_LIMIT_MS);
      // Drain final output on normal exit, but do not wait forever for inherited pipe descriptors.
      const drained = closed || await new Promise(done => {
        const drainTimer = setTimeout(() => done(false), PIPE_DRAIN_MS);
        void closeEvent.then(() => { clearTimeout(drainTimer); done(true); });
      });
      if (!drained) errors.push('Command pipes did not close within the bounded drain period');
      child.stdout.destroy();
      child.stderr.destroy();
      child.unref();
      resolve({ exit_code: exitCode, signal: exitSignal, error: spawnError,
        cleanup: { status: verified && !errors.length ? 'passed' : 'failed', observed_processes: observed.size,
          remaining_pids: remaining.map(current => current.pid), errors: [...new Set(errors)],
          grace_ms: CLEANUP_GRACE_MS, limit_ms: CLEANUP_LIMIT_MS, pipe_drain_ms: PIPE_DRAIN_MS,
          pipes_drained: drained } });
    };
    const timer = setTimeout(() => { timedOut = true; void stop(); }, gate.timeout_ms);
    const monitor = setInterval(() => {
      try { observe(); } catch (error) { errors.push(`Process observation: ${error.message}`); void stop(); }
    }, PROCESS_POLL_MS);
    const append = chunk => {
      bytes += chunk.length;
      if (bytes > MAX_LOG) { exceeded = true; void stop(); return; }
      chunks.push(chunk);
    };
    child.stdout.on('data', append);
    child.stderr.on('data', append);
    child.on('error', error => { spawnError = error.message; void stop(); });
    child.on('exit', (code, reason) => { exitCode = code; exitSignal = reason; void stop(); });
    child.on('close', () => { closed = true; resolveClosed(); });
    try { observe(); } catch (error) { errors.push(`Process observation: ${error.message}`); void stop(); }
  });
  const log = Buffer.concat(chunks);
  const filename = `${gate.id}.log`;
  writeFileSync(path.join(directory, filename), log, { flag: 'wx' });
  return { id: gate.id, script: gate.script, requested: true,
    status: result.cleanup.status !== 'passed' ? 'cleanup_failed' : timedOut ? 'timed_out' : exceeded ? 'output_limit' : result.error ? 'unavailable' : result.exit_code === 0 ? 'passed' : 'failed',
    command: [process.execPath, ...argv], cwd: PACKAGE, started_at: startedAt, finished_at: new Date().toISOString(),
    ...result, timeout_ms: gate.timeout_ms, timed_out: timedOut, output_limit_exceeded: exceeded,
    log: { path: filename, bytes: log.length, sha256: hash(log), truncated: exceeded } };
}

export function preservePrevious(root, directory, gate) {
  const name = gate.id === 'example_rendering' ? 'render-manifest.json' : gate.id === 'browser_execution' ? 'browser-results.json' : null;
  if (!name) return;
  const relative = `${PACKAGE}/artifacts/${name}`;
  const filename = path.join(root, relative);
  if (existsSync(filename)) {
    const bytes = readEvidence(root, relative); // Reject links and oversized/non-file artefacts before replacing.
    writeFileSync(path.join(directory, `previous-${name}`), bytes, { flag: 'wx' });
    unlinkSync(filename);
  }
}

function retainEvidence(root, directory, relative, destination) {
  const bytes = readEvidence(root, relative);
  writeFileSync(path.join(directory, destination), bytes, { flag: 'wx' });
  return { path: destination, bytes: bytes.length, sha256: hash(bytes) };
}

/** Validate a retained receipt only; calling this helper does not execute its gate. */
export function validateGateEvidence(root, directory, gate) {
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
    const relative = BROWSER_REPORT;
    const report = JSON.parse(readEvidence(root, relative));
    const stats = report.stats;
    const projects = ['chromium-wide', 'chromium-narrow', 'chromium-css-zoom-200'];
    const perProject = 173;
    const tests = [];
    function collect(suites) {
      for (const suite of suites) {
        for (const spec of suite.specs ?? []) tests.push(...spec.tests);
        collect(suite.suites ?? []);
      }
    }
    collect(report.suites ?? []);
    if (stats?.expected !== projects.length * perProject || stats.unexpected !== 0 || stats.skipped !== 0 || stats.flaky !== 0 ||
        (report.errors?.length ?? 0) !== 0 || tests.length !== stats.expected ||
        projects.some(name => tests.filter(test => test.projectName === name).length !== perProject) ||
        tests.some(test => test.status !== 'expected' || test.results?.length !== 1 || test.results[0].status !== 'passed')) {
      throw new Error('Browser receipt requires 173 passing cases per Chromium project with no failures, retries or skips');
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
    inventory: before.inventory, profile_inventory: before.profile_inventory,
    installed_versions: null, auditor: auditorIdentity(before.source),
    fresh_build: { id: FRESH_BUILD.id, script: FRESH_BUILD.script, requested: execute, status: 'not_run', reason: 'Not requested' },
    gates: GATES.map(gate => ({ id: gate.id, script: gate.script,
      requested: execute && (gate.id !== 'browser_execution' || browser), status: 'not_run', reason: 'Not requested' })),
    claims: { structural_inventory_complete: before.inventory.status === 'passed', requested_checks_passed: false,
      clinical_qualification: false, canonical_integration_verified: false, upstream_acceptance_verified: false,
      release_or_deployment_verified: false, github_receiving_verified: false, general_diagram_qualification: false },
    limitations: [
      'Inventory checks structural presence and bindings; they do not prove method semantics or rendering correctness.',
      'Domain-profile inventory checks planned metadata and supplied source links; it does not execute acceptance cases, review external sources or qualify a clinical diagram.',
      'The offline audit does not query GitHub, upstream acceptance, clinical approval or deployment.',
      'Execution reuses existing synthetic tests and their finite scope; a pass does not qualify all possible inputs.',
      'npm offline mode prevents dependency fetching; this is not network sandboxing. The browser harness uses local loopback.',
      'Installed dependency versions are compared with the lock; this is not a full node_modules integrity verification.',
      'POSIX cleanup supervises observed process identities; descendants reparented before observation and hostile PID races are outside this trusted-code boundary.',
      'Generated-output checks precede commands but do not isolate the checkout from concurrent filesystem changes; do not edit or run another producer during the audit.',
    ], findings: [] };
  let stopped = before.inventory.status !== 'passed' || !profileInventoryComplete(before.profile_inventory);
  let cli;
  if (execute && !stopped) {
    try {
      if (!report.auditor.matches_target || !report.auditor.unchanged_on_disk) {
        throw new Error('Executing auditor must match the target checkout auditor and remain unchanged on disk');
      }
      cli = npmCli();
      report.installed_versions = installedVersions(before.root, before.lock);
      report.generated_output_preflight = checkGeneratedDirectories(before.root);
      rmSync(path.join(before.root, PACKAGE, 'dist'), { recursive: true, force: true });
      report.fresh_build = await executeGate(FRESH_BUILD, before.root, directory, cli);
      report.fresh_build.cleaned_dist = true;
      if (report.fresh_build.status === 'passed') {
        try { report.fresh_build.evidence = buildEvidence(before.root, before.source); }
        catch (error) { report.fresh_build.status = 'incomplete'; report.fresh_build.reason = error.message; }
      }
      stopped = report.fresh_build.status !== 'passed';
    }
    catch (error) {
      report.fresh_build = { ...report.fresh_build, status: 'unavailable', reason: error.message };
      stopped = true;
    }
  }
  if (execute && report.fresh_build.status === 'not_run') report.fresh_build.reason = 'Source inventory did not pass';
  for (let index = 0; index < GATES.length; index++) {
    const gate = GATES[index];
    if (!report.gates[index].requested) continue;
    if (stopped) {
      if (report.gates[index].status === 'not_run') report.gates[index].reason = 'Inventory, prerequisite or earlier requested gate did not pass';
      continue;
    }
    try {
      checkGeneratedDirectories(before.root);
      if (buildEvidence(before.root, before.source).sha256 !== report.fresh_build.evidence.sha256) {
        throw new Error('Fresh compiled output changed before the requested gate');
      }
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
  const afterAuditor = auditorIdentity(before.source);
  report.auditor.unchanged_on_disk = afterAuditor.unchanged_on_disk;
  report.auditor.support_modules = afterAuditor.support_modules;
  if (execute && !report.auditor.unchanged_on_disk) report.findings.push('Executing auditor changed or became unavailable during the audit');
  report.source_unchanged = before.source.sha256 === after.source.sha256 && before.git.commit === after.git.commit;
  if (!report.source_unchanged || after.inventory.status !== 'passed' || !profileInventoryComplete(after.profile_inventory)) {
    report.findings.push('Audited source or planned domain-profile metadata changed or is incomplete');
  }
  report.compiled_output_unchanged = null;
  if (report.fresh_build.status === 'passed') {
    try {
      report.compiled_output_unchanged = buildEvidence(before.root, before.source).sha256 === report.fresh_build.evidence.sha256;
      if (!report.compiled_output_unchanged) report.findings.push('Fresh compiled output changed during the audit');
    } catch (error) { report.compiled_output_unchanged = false; report.findings.push(error.message); }
  }
  for (const gate of [report.fresh_build, ...report.gates]) {
    if (gate.log && hash(readFileSync(path.join(directory, gate.log.path))) !== gate.log.sha256) report.findings.push(`Command log integrity failed: ${gate.id}`);
  }
  const requested = report.gates.filter(gate => gate.requested);
  for (const type of report.inventory.types) {
    type.execution = report.gates[0].status === 'passed' ? 'included_in_passed_common_suite' : 'not_established';
    type.example_rendering = report.gates[2].status;
    type.browser_execution = report.gates[3].status;
  }
  report.claims.requested_checks_passed = execute && report.fresh_build.status === 'passed' && report.compiled_output_unchanged &&
    requested.length > 0 && requested.every(gate => gate.status === 'passed') &&
    before.inventory.status === 'passed' && profileInventoryComplete(before.profile_inventory) && report.source_unchanged && !report.findings.length;
  report.status = before.inventory.status === 'passed' && profileInventoryComplete(before.profile_inventory) && report.source_unchanged && !report.findings.length &&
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

