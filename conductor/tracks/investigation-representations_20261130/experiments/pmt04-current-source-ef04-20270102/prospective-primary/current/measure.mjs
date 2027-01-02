// Reconstructed PM-T04 instrument for a distinct reviewed replication.
// Retains the old fresh-process sample/run seam; adds durable workspace writes.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { readFileSync, writeFileSync, mkdirSync, openSync, closeSync, fsyncSync, renameSync, existsSync, statfsSync } from 'node:fs';
import { join, resolve, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';
import os from 'node:os';
import { fixture, boundaryFixture, assertFixtureControl } from './fixtures.mjs';

const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const json = value => JSON.stringify(value, null, 2) + '\n';
const [mode, sourceArgument, configArgument, outputArgument, slotArgument] = process.argv.slice(2);
const root = resolve(sourceArgument ?? '.'); const packageRoot = join(root, 'packages/mermaid-clinical-diagrams');
const optionalFile = path => { try { return readFileSync(path, 'utf8'); } catch { return null; } };
const errorInfo = error => ({ name: error?.name ?? 'Error', message: error?.message ?? String(error),
  code: error?.code ?? null, diagnostics: error?.diagnostics ?? null, limit: error?.limit ?? error?.cause?.limit ?? null });
const flushDirectory = path => { const fd = openSync(path, 'r'); try { fsyncSync(fd); } finally { closeSync(fd); } };
function writeText(path, content) {
  const fd = openSync(path, 'wx');
  try { writeFileSync(fd, content); fsyncSync(fd); } finally { closeSync(fd); }
  flushDirectory(dirname(path));
}
function writeJson(path, value, fresh = true) {
  if (fresh) assert.ok(!existsSync(path), `Refusing to replace ${path}`);
  const next = path + '.next'; writeText(next, json(value)); renameSync(next, path); flushDirectory(dirname(path));
}
const directory = path => { mkdirSync(path, { recursive: false }); flushDirectory(dirname(path)); };
const availableBytes = path => { const value = statfsSync(path); return value.bavail * value.bsize; };

export function classifyProcess(result, record) {
  if (result.error?.code === 'ETIMEDOUT') return 'timeout';
  if (result.error || result.signal || result.status !== 0) return 'execution_error';
  if (!record || record.status !== 'passed') return 'failed';
  return 'passed';
}

export function classifyRecoverySlot(row, start, child) {
  if (row.completedAt) return row.status;
  if (row.status === 'not_run' && !start && !child) return 'not_run';
  if (row.status === 'launch_intent' && !start && !child) return 'launch_status_unknown';
  if (row.status === 'launch_intent' && start && !child?.completedAt) return 'interrupted';
  if (row.status === 'launch_intent' && start && child?.completedAt) return 'parent_completion_missing';
  return 'inconsistent_receipts';
}

function hostFingerprint() {
  return { observedAt: new Date().toISOString(), node: process.version, versions: process.versions,
    nodeExecutable: process.execPath, nodeExecArgv: process.execArgv,
    runtimeEnvironment: Object.fromEntries(['NODE_OPTIONS', 'NODE_ENV', 'UV_THREADPOOL_SIZE', 'TZ', 'LANG', 'LC_ALL'].map(name => [name, process.env[name] ?? null])),
    platform: process.platform, arch: process.arch, osType: os.type(), osRelease: os.release(), osVersion: os.version(),
    osReleaseFile: optionalFile('/etc/os-release'), cpuModels: [...new Set(os.cpus().map(c => c.model))],
    logicalCpus: os.cpus().length, availableParallelism: os.availableParallelism(),
    cpuSpeedsMHz: [...new Set(os.cpus().map(c => c.speed))], totalMemoryBytes: os.totalmem(), freeMemoryBytes: os.freemem(),
    loadAverage: os.loadavg(), uptimeSeconds: os.uptime(), processCpuAffinity: optionalFile('/proc/self/status')?.split('\n').filter(x => /^(Cpus_allowed_list|Mems_allowed_list):/u.test(x)),
    processLimits: optionalFile('/proc/self/limits'), processCgroup: optionalFile('/proc/self/cgroup'),
    cgroup: Object.fromEntries(['cpu.max', 'cpu.stat', 'memory.max', 'memory.current', 'memory.events', 'cpuset.cpus.effective'].map(name => [name, optionalFile('/sys/fs/cgroup/' + name)])),
    cgroupInterpretation: 'Missing quota files mean unobservable, not unlimited.',
    memoryMethod: 'Linux process.resourceUsage().maxRSS: child high-water KiB captured after assertions and flushed SVG output, before final receipt and stdout. Includes imports/setup/postchecks.',
    pipelinePeakRssMethod: 'Cumulative process high-water at timed pipeline end, including imports/setup; not a pipeline-only peak or a delta.',
    fontEnvironment: 'DOM-free Node; actual Mermaid/core tableMeasurer delegation. No browser or actual system-font measurement.' };
}

function checkSource(config) {
  const manifestBytes = readFileSync(join(root, 'source-manifest.json')); const manifest = JSON.parse(manifestBytes);
  assert.equal(sha(manifestBytes), config.sourceManifestSha256); assert.equal(manifest.sourceRevision, config.sourceRevision);
  for (const item of manifest.files) {
    const bytes = readFileSync(join(root, item.path)); assert.equal(bytes.length, item.bytes); assert.equal(sha(bytes), item.sha256, item.path);
  }
  return { sourceRevision: manifest.sourceRevision, packageTree: manifest.tree, filesVerified: manifest.files.length,
    manifestSha256: config.sourceManifestSha256,
    runtimeFiles: Object.fromEntries(manifest.files.filter(x => /\/src\/.*\.mjs$/u.test(x.path)).map(x => [x.path, x.sha256])) };
}

function checkDependencies(config) {
  const bytes = readFileSync(config.dependencyManifestPath); assert.equal(sha(bytes), config.dependencyManifestSha256);
  const manifest = JSON.parse(bytes); assert.equal(manifest.requiredVersionsMatch, true);
  for (const entry of manifest.files) {
    const contents = readFileSync(join(manifest.moduleDirectory, entry.path));
    assert.equal(contents.length, entry.bytes); assert.equal(sha(contents), entry.sha256, entry.path);
  }
  return { manifestSha256: config.dependencyManifestSha256, filesVerified: manifest.files.length,
    moduleDirectory: manifest.moduleDirectory, versions: manifest.versions };
}

export function verifyExecutionBindings(config) {
  assert.ok(['pilot', 'primary'].includes(config.phase));
  assert.equal(config.studyId, 'PM-T04-current-source-applicability-20270102-r1');
  assert.equal(config.sourceRevision, 'ef04a29820a27c9ef3d6d9c2db517e1679867b7c');
  assert.equal(config.sourceManifestSha256, '747d4527da9e998189f80d139ede1d786139f9a486bbd14180fbb189c8b27a81');
  assert.equal(resolve(config.runnerPath), fileURLToPath(import.meta.url));
  assert.equal(resolve(config.fixturePath), fileURLToPath(new URL('./fixtures.mjs', import.meta.url)));
  assert.equal(resolve(config.analysisPath), fileURLToPath(new URL('./analyse.py', import.meta.url)));
  const bindings = { runner: ['runnerPath', 'runnerSha256'], fixtures: ['fixturePath', 'fixtureSha256'],
    analysis: ['analysisPath', 'analysisSha256'], protocol: ['protocolPath', 'protocolSha256'], plan: ['planPath', 'planSha256'] };
  const digests = {};
  for (const [name, [pathKey, digestKey]] of Object.entries(bindings)) {
    digests[name] = sha(readFileSync(config[pathKey])); assert.equal(digests[name], config[digestKey], `Changed ${name} before launch`);
  }
  const plan = JSON.parse(readFileSync(config.planPath));
  assert.equal(plan.studyId, config.studyId); assert.equal(plan.sourceRevision, config.sourceRevision);
  assert.equal(plan.sourceManifestSha256, config.sourceManifestSha256);
  assert.equal(plan.processTimeoutMs, config.processTimeoutMs); assert.deepEqual(plan.budgets, config.budgets);
  assert.deepEqual(config.slots, plan[config.phase === 'primary' ? 'primarySlots' : 'pilotSlots'], 'Exact reviewed slot order and expectations');
  const reviewBytes = readFileSync(config.reviewReceiptPath); assert.equal(sha(reviewBytes), config.reviewReceiptSha256);
  const review = JSON.parse(reviewBytes);
  assert.equal(review.reviewDisposition, 'accepted', 'An accepted independent panel disposition is required');
  assert.equal(review.reviewClass, 'agent-panel-engineering');
  assert.ok(Array.isArray(review.acceptedExecutionPhases) && review.acceptedExecutionPhases.includes(config.phase), 'Review must accept this execution phase');
  assert.equal(review.studyId, config.studyId); assert.equal(review.sourceRevision, config.sourceRevision);
  assert.equal(review.sourceManifestSha256, config.sourceManifestSha256);
  assert.deepEqual(review.instrumentDigests, digests, 'Review must bind the exact reviewed instruments, protocol and plan');
  assert.deepEqual(review.unresolvedFindings, [], 'All material panel findings must be resolved');
  assert.ok(review.reviewer && review.reviewer !== '/root/release_upstream', 'Independent reviewer identity required');
  assert.ok(Number.isFinite(Date.parse(review.recordedAt)) && Date.parse(review.recordedAt) <= Date.now(), 'Review timestamp must precede launch');
  return { instrumentDigests: digests, registeredSlots: config.slots.length,
    review: { reviewer: review.reviewer, recordedAt: review.recordedAt, disposition: review.reviewDisposition,
      acceptedExecutionPhases: review.acceptedExecutionPhases, sha256: config.reviewReceiptSha256 } };
}

function assertGeometry(document, layout, svg, record) {
  const check = (name, passed) => record.checks.push({ name, passed });
  check('person_ids', JSON.stringify(layout.nodes.map(x => x.id).sort()) === JSON.stringify(document.persons.map(x => x.id).sort()));
  check('parentage_ids', JSON.stringify(layout.parentages.map(x => x.id).sort()) === JSON.stringify(document.parentages.map(x => x.id).sort()));
  check('finite_positive_extent', Number.isFinite(layout.width) && Number.isFinite(layout.height) && layout.width > 0 && layout.height > 0);
  check('finite_coordinates', layout.nodes.every(n => [n.x, n.y, n.box.x, n.box.y, n.box.width, n.box.height].every(Number.isFinite)));
  const nodes = new Map(layout.nodes.map(n => [n.id, n]));
  check('genetic_generation_precedes_child', document.parentages.filter(e => e.kind === 'genetic').every(e => nodes.get(e.parentId).y < nodes.get(e.childId).y));
  check('nonoverlapping_person_boxes', layout.nodes.every((a, i) => layout.nodes.slice(i + 1).every(b => !(a.box.x < b.box.x + b.box.width && b.box.x < a.box.x + a.box.width && a.box.y < b.box.y + b.box.height && b.box.y < a.box.y + a.box.height))));
  check('source_edge_identity_and_endpoints', layout.parentages.every(e => {
    const supplied = document.parentages.find(p => p.id === e.id); const child = nodes.get(supplied?.childId); const end = e.points.at(-1);
    return supplied && e.parentId === supplied.parentId && e.childId === supplied.childId && e.kind === supplied.kind
      && end?.x === child?.x && end?.y === child.y - child.radius && e.points.every(p => Number.isFinite(p.x) && Number.isFinite(p.y));
  }));
  const ids = [...svg.matchAll(/<g\b[^>]*class="pedigree-person"[^>]*data-id="([^"]+)"/gu)].map(m => m[1]).sort();
  check('rendered_person_ids', JSON.stringify(ids) === JSON.stringify(document.persons.map(p => p.id).sort()));
  const raw = /<desc\b[^>]*class="pedigree-source-metadata"[^>]*>([\s\S]*?)<\/desc>/u.exec(svg)?.[1];
  const entities = { '&amp;': '&', '&quot;': '"', '&apos;': "'", '&lt;': '<', '&gt;': '>' };
  const retained = raw === undefined ? null : JSON.parse(raw.replace(/&(?:amp|quot|apos|lt|gt);/gu, v => entities[v])).source;
  try { assert.deepEqual(retained, document); check('rendered_canonical_source', true); } catch { check('rendered_canonical_source', false); }
  record.extent = { width: layout.width, height: layout.height };
}

async function sample(config, slot, output) {
  writeJson(join(output, 'process-start.json'), { studyId: config.studyId, id: slot.id, pid: process.pid, ppid: process.ppid,
    confirmedStartedAt: new Date().toISOString(), sourceRevision: config.sourceRevision });
  const item = slot.kind === 'boundary' ? boundaryFixture(slot.boundary) : fixture(slot.stratum, slot.count);
  const encoded = json(item.document); const original = structuredClone(item.document);
  const record = { id: slot.id, studyId: config.studyId, sourceRevision: config.sourceRevision, startedAt: new Date().toISOString(),
    slot, status: 'running', pipelineCompleted: false, checks: [], sourceBytes: Buffer.byteLength(item.source), sourceCodeUnits: item.source.length,
    sourceLines: item.source.split('\n').length, canonicalBytes: Buffer.byteLength(encoded), canonicalCodeUnits: encoded.length,
    persons: item.document.persons.length, parentages: item.document.parentages.length, unions: item.document.unions.length,
    sourceSha256: sha(item.source), canonicalSha256: sha(encoded), checksAfterTimedPipeline: true };
  const checkpoint = () => writeJson(join(output, 'receipt.json'), record, false);
  checkpoint(); writeText(join(output, 'input.mmd'), item.source); writeText(join(output, 'input.json'), encoded);
  if (item.encodedJson) { writeText(join(output, 'bounded-input.json'), item.encodedJson); record.boundedJsonBytes = Buffer.byteLength(item.encodedJson); record.boundedJsonCodeUnits = item.encodedJson.length; }
  const api = await import(pathToFileURL(join(packageRoot, 'src/index.mjs')).href);
  const require = createRequire(join(packageRoot, 'package.json'));
  let host; let observedLayout; const calls = { width: 0, metrics: 0 };
  if (slot.path === 'native') {
    const { createMermaid } = await import(pathToFileURL(require.resolve('mermaid')).href);
    const { tableMeasurer } = await import(pathToFileURL(require.resolve('@mermaid-js/core/text')).href);
    host = createMermaid();
    await host.registerExternalDiagrams([{ ...api.pedigreeDiagram,
      layout(model, context) { observedLayout = api.pedigreeDiagram.layout(model, context); return observedLayout; } }]);
    host.initialize({ startOnLoad: false, securityLevel: 'strict', theme: 'default', fontFamily: 'monospace',
      themeVariables: { fontSize: '14px' }, measurer: { id: `pmt04-observed-${tableMeasurer.id}`,
        width(...args) { calls.width++; return tableMeasurer.width(...args); },
        metrics(...args) { calls.metrics++; return tableMeasurer.metrics(...args); } } });
    record.measurer = { basis: tableMeasurer.id, wrapper: 'count calls, delegate unchanged return values', browser: false };
  }
  const started = performance.now();
  try {
    if (slot.kind === 'boundary') {
      let result; let error;
      try {
        if (slot.entry === 'validate') {
          result = api.validatePedigree(item.document);
          if (!result.valid) error = { name: 'CanonicalValidationRejection', message: 'Invalid canonical pedigree', diagnostics: result.diagnostics };
        } else if (slot.entry === 'prepare') result = (await host.prepare(item.source)).parse.model;
        else if (slot.entry === 'parse') result = api.parsePedigree(item.source);
        else if (slot.entry === 'standalone') result = api.assertStandalonePedigreeSource(item.source);
        else if (slot.entry === 'deserialize') result = api.deserializePedigree(item.encodedJson);
        else throw new Error('Unknown frozen entry');
      } catch (caught) { error = errorInfo(caught); }
      record.pipelineMs = performance.now() - started; record.pipelineCompleted = true;
      record.observed = error ? 'rejected' : 'admitted'; record.error = error ?? null;
      record.checks.push({ name: 'expected_admission', passed: record.observed === slot.expected });
      if (slot.expected === 'rejected') record.checks.push({ name: 'expected_diagnostic', passed: Boolean(error && new RegExp(slot.diagnostic).test(JSON.stringify(error))) });
      else if (slot.entry !== 'validate') {
        try { assert.deepEqual(result, item.document); record.checks.push({ name: 'source_preserved', passed: true }); }
        catch { record.checks.push({ name: 'source_preserved', passed: false }); }
      }
      record.renderAttempted = false;
    } else {
      let layout; let svg; let preparedDocument;
      if (slot.path === 'native') {
        const prepared = await host.prepare(item.source); record.prepareMs = performance.now() - started; preparedDocument = prepared.parse.model;
        const rendered = host.renderSync(item.source, { id: slot.id }); svg = rendered.svg; layout = observedLayout; record.warnings = rendered.warnings;
      } else {
        const valid = api.validatePedigree(item.document); assert.ok(valid.valid, JSON.stringify(valid.diagnostics));
        layout = api.layoutPedigree(item.document); svg = api.renderPedigree(item.document, { id: slot.id });
      }
      record.pipelineMs = performance.now() - started; record.pipelineCompleted = true;
      record.pipelinePeakRssKiB = process.resourceUsage().maxRSS;
      if (slot.path === 'native') assert.deepEqual(preparedDocument, item.document, 'Independent canonical oracle');
      assertGeometry(item.document, layout, svg, record); api.assertStandaloneSvg(svg); record.checks.push({ name: 'inert_svg', passed: true });
      if (slot.path === 'native') record.checks.push({ name: 'native_measurer_invoked', passed: calls.width > 0 && calls.metrics > 0 });
      record.measurerCalls = calls; record.svgBytes = Buffer.byteLength(svg); record.svgCodeUnits = svg.length; record.svgSha256 = sha(svg);
      writeText(join(output, 'result.svg'), svg); record.renderAttempted = true;
    }
    assert.deepEqual(item.document, original); record.checks.push({ name: 'input_unchanged', passed: true });
    record.status = record.checks.every(c => c.passed) ? 'passed' : 'failed';
  } catch (error) { record.status = 'failed'; record.error = errorInfo(error); record.elapsedUntilFailureMs = performance.now() - started; }
  finally {
    record.maxRssKiB = process.resourceUsage().maxRSS;
    record.rssCapturePosition = 'After assertions and SVG write/flush, before final receipt serialization/persistence and stdout; for failures, at catch/finally';
    record.completedAt = new Date().toISOString(); checkpoint();
  }
  return record;
}

if (mode === 'self-check') {
  assertFixtureControl();
  assert.equal(classifyProcess({ status: 0, signal: null }, { status: 'passed' }), 'passed');
  assert.equal(classifyProcess({ status: 0, signal: null }, { status: 'failed' }), 'failed');
  assert.equal(classifyProcess({ status: 1, signal: null }, { status: 'passed' }), 'execution_error');
  assert.equal(classifyProcess({ status: null, signal: 'SIGKILL' }, { status: 'running' }), 'execution_error');
  assert.equal(classifyProcess({ status: null, signal: 'SIGTERM', error: { code: 'ETIMEDOUT' } }, null), 'timeout');
  assert.equal(classifyProcess({ status: 0, signal: null }, null), 'failed');
  const controls = [
    { name: 'never_launched', row: { status: 'not_run' }, start: null, child: null, expected: 'not_run' },
    { name: 'intent_before_start', row: { status: 'launch_intent' }, start: null, child: null, expected: 'launch_status_unknown' },
    { name: 'confirmed_start_without_completion', row: { status: 'launch_intent' }, start: { pid: 123, confirmedStartedAt: 'synthetic-control' }, child: { status: 'running' }, expected: 'interrupted' },
    { name: 'child_finished_parent_missing', row: { status: 'launch_intent' }, start: { pid: 123 }, child: { status: 'passed', completedAt: 'synthetic-control' }, expected: 'parent_completion_missing' },
    { name: 'terminated_failed_process', row: { status: 'execution_error', completedAt: 'synthetic-control' }, start: { pid: 123 }, child: { status: 'running' }, expected: 'execution_error' },
    { name: 'unregistered_child_artifact', row: { status: 'not_run' }, start: { pid: 123 }, child: null, expected: 'inconsistent_receipts' },
  ];
  for (const item of controls) { item.observed = classifyRecoverySlot(item.row, item.start, item.child); assert.equal(item.observed, item.expected); }
  console.log(json({ status: 'passed', benchmarkExecuted: false, productionRuntimeImported: false,
    fixtureControls: 'passed', processClassifierControls: 'passed', recoveryControls: controls }));
} else if (mode === 'check-bindings') {
  const config = JSON.parse(readFileSync(resolve(configArgument)));
  console.log(json({ status: 'passed', benchmarkExecuted: false, productionRuntimeImported: false, bindings: verifyExecutionBindings(config) }));
} else if (mode === 'sample') {
  const config = JSON.parse(readFileSync(resolve(configArgument))); const slot = config.slots.find(s => s.id === slotArgument);
  assert.ok(slot, 'Slot must be registered'); const result = await sample(config, slot, resolve(outputArgument));
  console.log(JSON.stringify({ id: slot.id, status: result.status }));
} else if (mode === 'reconcile') {
  const output = resolve(outputArgument); const receipt = JSON.parse(readFileSync(join(output, 'receipt.json')));
  const readOptional = path => { try { return JSON.parse(readFileSync(path)); } catch (e) { if (e.code === 'ENOENT') return null; return { unreadable: errorInfo(e) }; } };
  const rows = receipt.slots.map(row => {
    const start = readOptional(join(output, row.id, 'process-start.json')); const child = readOptional(join(output, row.id, 'receipt.json'));
    return { id: row.id, originalStatus: row.status, recoveryStatus: start?.unreadable || child?.unreadable ? 'inconsistent_receipts' : classifyRecoverySlot(row, start, child),
      start, childFinalPresent: Boolean(child?.completedAt), pipelineMeasurementPresent: Number.isFinite(child?.pipelineMs), rssMeasurementPresent: Number.isFinite(child?.maxRssKiB) };
  });
  writeJson(join(output, 'recovery-assessment.json'), { studyId: receipt.studyId, recordedAt: new Date().toISOString(),
    mode: 'read_only_assessment_of_existing_slots; no_resume_or_replacement', originalReceiptSha256: sha(readFileSync(join(output, 'receipt.json'))), rows });
  console.log(JSON.stringify({ assessedSlots: rows.length, benchmarkExecuted: false }));
} else if (mode === 'run') {
  const configPath = resolve(configArgument); const configBytes = readFileSync(configPath); const config = JSON.parse(configBytes); const output = resolve(outputArgument);
  assert.ok(output.startsWith(resolve(config.durableRoot) + '/'), 'Raw evidence must remain in the registered persistent workspace root');
  assert.ok(resolve(config.durableRoot).startsWith('/workspace/'), 'Disposable /tmp is not an evidence destination');
  assert.equal(new Set(config.slots.map(s => s.id)).size, config.slots.length); directory(output);
  const records = config.slots.map(slot => ({ id: slot.id, status: 'not_run' }));
  const receipt = { schemaVersion: 3, studyId: config.studyId, phase: config.phase, runnerPid: process.pid, configSha256: sha(configBytes), startedAt: new Date().toISOString(),
    runnerSha256: sha(readFileSync(fileURLToPath(import.meta.url))), fixtureSha256: sha(readFileSync(new URL('./fixtures.mjs', import.meta.url))),
    status: 'running', hostBefore: hostFingerprint(), source: null, slots: records, availableBytesBefore: availableBytes(output) };
  const save = () => writeJson(join(output, 'receipt.json'), receipt, false); save();
  try {
    assert.equal(process.platform, 'linux', 'Frozen maxRSS unit is Linux KiB');
    assert.equal(receipt.runnerSha256, config.runnerSha256); assert.equal(receipt.fixtureSha256, config.fixtureSha256);
    assert.ok(['pilot', 'primary'].includes(config.phase));
    assert.equal(config.slots.length, config.phase === 'primary' ? 110 : 10);
    assert.equal(config.processTimeoutMs, 30000);
    assert.deepEqual(config.budgets, { canonical: { pipelineMs: 29763, maxRssKiB: 111616 }, native: { pipelineMs: 29763, maxRssKiB: 111616 } });
    assert.ok(config.executionAuthorization?.integratorMessage, 'Integrator execution window is required');
    assert.ok(config.reviewReceiptPath && config.reviewReceiptSha256, 'Independent review evidence is required');
    receipt.executionBindings = verifyExecutionBindings(config);
    if (config.phase === 'primary') {
      assert.ok(Date.parse(config.frozenAt) < Date.parse(receipt.startedAt), 'Primary must follow freeze');
      assert.ok(config.minimumFreeBytes >= 128 * 1024 * 1024);
      const remoteBytes = readFileSync(config.remoteFreezeReceiptPath); const remote = JSON.parse(remoteBytes);
      assert.equal(remote.configSha256, receipt.configSha256); assert.equal(remote.sourceRevision, config.sourceRevision);
      assert.equal(remote.repository, 'edithatogo/rcagent'); assert.match(remote.remoteCommit, /^[0-9a-f]{40}$/u);
      assert.ok(Date.parse(remote.confirmedAt) < Date.parse(receipt.startedAt));
      receipt.remoteFreeze = { ...remote, receiptSha256: sha(remoteBytes) };
    }
    assert.ok(receipt.availableBytesBefore >= config.minimumFreeBytes, 'Insufficient durable storage before execution');
    receipt.source = checkSource(config); receipt.dependencies = checkDependencies(config); save();
    for (const [i, slot] of config.slots.entries()) {
      if (availableBytes(output) < 16 * 1024 * 1024) { receipt.stopReason = 'Less than16MiB workspace space remains; registered remainder not run'; break; }
      const destination = join(output, slot.id); directory(destination);
      const args = [fileURLToPath(import.meta.url), 'sample', root, configPath, destination, slot.id];
      records[i] = { id: slot.id, status: 'launch_intent', argv: [process.execPath, ...args], launchIntentAt: new Date().toISOString() }; save();
      const before = performance.now(); const result = spawnSync(process.execPath, args, { encoding: 'utf8', timeout: config.processTimeoutMs, maxBuffer: 1024 * 1024 });
      const duration = performance.now() - before; writeText(join(destination, 'stdout.log'), result.stdout ?? ''); writeText(join(destination, 'stderr.log'), result.stderr ?? '');
      let record; let start; try { record = JSON.parse(readFileSync(join(destination, 'receipt.json'))); } catch { record = null; }
      try { start = JSON.parse(readFileSync(join(destination, 'process-start.json'))); } catch { start = null; }
      const row = { ...records[i], status: classifyProcess(result, record), processExitCode: result.status, signal: result.signal,
        pidReturnedBySpawner: result.pid ?? null, confirmedStart: start, spawnError: result.error ? errorInfo(result.error) : null,
        coldProcessMs: duration, completedAt: new Date().toISOString(), record,
        stdoutSha256: sha(result.stdout ?? ''), stderrSha256: sha(result.stderr ?? '') };
      if (slot.kind !== 'boundary') {
        const budget = config.budgets[slot.path]; row.budgetChecks = { pipeline: record?.pipelineCompleted === true && Number.isFinite(record?.pipelineMs) && record.pipelineMs >= 0 && record.pipelineMs <= budget.pipelineMs,
          processRss: Number.isFinite(record?.maxRssKiB) && record.maxRssKiB > 0 && record.maxRssKiB <= budget.maxRssKiB };
      }
      records[i] = row; save();
    }
    receipt.sourceAfter = checkSource(config); receipt.dependenciesAfter = checkDependencies(config);
    receipt.status = receipt.stopReason ? 'incomplete' : records.every(r => r.status === 'passed' && (!r.budgetChecks || Object.values(r.budgetChecks).every(Boolean))) ? 'passed' : 'failed';
  } catch (error) { receipt.status = 'setup_or_orchestration_failure'; receipt.error = errorInfo(error); }
  finally { receipt.hostAfter = hostFingerprint(); receipt.availableBytesAfter = availableBytes(output); receipt.completedAt = new Date().toISOString(); save(); }
  console.log(JSON.stringify({ status: receipt.status, plannedSlots: config.slots.length, terminatedSlots: records.filter(r => r.completedAt).length }));
  if (receipt.status !== 'passed') process.exitCode = 1;
} else throw new Error('Mode must be self-check, check-bindings, sample, reconcile or run');
