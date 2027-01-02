import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const json = value => JSON.stringify(value, null, 2) + '\n';
const [mode, sourceArgument, configOrTopology, countOrOutput, sampleOutput] = process.argv.slice(2);
const root = resolve(sourceArgument); const packageRoot = join(root, 'packages/mermaid-clinical-diagrams');
const revision = execFileSync('git', ['rev-parse', 'HEAD'], { cwd: root, encoding: 'utf8' }).trim();

function fixture(topology, count) {
  const persons = Array.from({ length: count }, (_, n) => ({ id: 'P' + n, label: '[Synthetic ' + n + ']', displaySymbol: ['diamond', 'circle', 'square'][n % 3], sourceRefs: ['S'] }));
  const document = { schemaVersion: '0.3.0', kind: 'pedigree', notationProfile: 'nsgc-pedigree-2008-2022-2025corr', dataClassification: 'synthetic', id: 'SCALE_' + topology + '_' + count, title: '[Artificial scalability family]', sources: [{ id: 'S', label: '[Original artificial source]', kind: 'synthetic-fixture' }], persons, unions: [], parentages: [] };
  const parent = (a, b, role, unionId) => ({ id: 'E_' + a + '_' + b, parentId: 'P' + a, childId: 'P' + b, kind: 'genetic', certainty: 'reported', role, sourceRefs: ['S'], ...(unionId ? { unionId } : {}) });
  if (topology === 'wide') {
    document.unions.push({ id: 'U', memberIds: ['P0', 'P1'], certainty: 'reported', sourceRefs: ['S'] });
    for (let n = 2; n < count; n++) document.parentages.push(parent(0, n, 'paternal', 'U'), parent(1, n, 'maternal', 'U'));
  } else if (topology === 'deep') {
    for (let n = 1; n < count; n++) document.parentages.push(parent(n - 1, n, 'paternal'));
  } else throw new Error('Unknown frozen topology');
  return document;
}

if (mode === 'sample') {
  const count = Number(countOrOutput); const output = resolve(sampleOutput);
  const document = fixture(configOrTopology, count); const encoded = json(document);
  const api = await import(pathToFileURL(join(packageRoot, 'src/index.mjs')).href);
  const checks = []; const check = (name, passed) => checks.push({ name, passed });
  const started = performance.now(); const validation = api.validatePedigree(document);
  const record = { topology: configOrTopology, count, sourceRevision: revision, expectedRejection: count > 200, sourceSha256: sha(encoded), sourceBytes: Buffer.byteLength(encoded), checks };
  writeFileSync(join(output, 'input.json'), encoded, { flag: 'wx' });
  if (count > 200) {
    check('existing_200_person_limit_rejects', !validation.valid && validation.diagnostics.some(item => item.code === 'ARRAY_SIZE' && item.path === '/persons'));
    record.diagnostics = validation.diagnostics; record.renderAttempted = false;
  } else {
    check('canonical_admitted', validation.valid);
    if (validation.valid) {
      const layout = api.layoutPedigree(document); const svg = api.renderPedigree(document, { id: 'scale-pedigree' });
      record.pipelineMs = performance.now() - started;
      check('person_count', layout.nodes.length === count);
      check('explicit_parentage_count', layout.parentages.length === (configOrTopology === 'wide' ? 2 * (count - 2) : count - 1));
      check('finite_positive_extent', Number.isFinite(layout.width) && Number.isFinite(layout.height) && layout.width > 0 && layout.height > 0);
      check('finite_node_coordinates', layout.nodes.every(node => Number.isFinite(node.x) && Number.isFinite(node.y)));
      const nodes = new Map(layout.nodes.map(node => [node.id, node]));
      check('parent_generation_precedes_child', document.parentages.every(edge => nodes.get(edge.parentId).y < nodes.get(edge.childId).y));
      check('noncoincident_source_centres', layout.nodes.every((node, i) => layout.nodes.slice(i + 1).every(other => node.x !== other.x || node.y !== other.y)));
      check('source_glyph_count', [...svg.matchAll(/<g\b[^>]*class="[^"]*\bpedigree-person\b[^"]*"/gu)].length === count);
      check('source_unchanged', json(document) === encoded);
      api.assertStandaloneSvg(svg); check('existing_inert_svg_gate', true);
      writeFileSync(join(output, 'result.svg'), svg, { flag: 'wx' });
      record.svgBytes = Buffer.byteLength(svg); record.svgSha256 = sha(svg); record.extent = { width: layout.width, height: layout.height };
    }
  }
  record.maxRssKiB = process.resourceUsage().maxRSS;
  record.outcome = checks.every(item => item.passed) ? 'passed' : 'failed';
  writeFileSync(join(output, 'receipt.json'), json(record), { flag: 'wx' });
  console.log(JSON.stringify({ outcome: record.outcome }));
} else if (mode === 'run') {
  const config = JSON.parse(readFileSync(resolve(configOrTopology), 'utf8')); const output = resolve(countOrOutput);
  assert.equal(revision, config.sourceRevision);
  mkdirSync(output, { recursive: false });
  const receipt = { schemaVersion: 1, phase: config.phase, sourceRevision: revision, configSha256: sha(readFileSync(resolve(configOrTopology))), startedAt: new Date().toISOString(), runtime: { node: process.version, platform: process.platform, arch: process.arch }, sourceFiles: {}, records: [] };
  for (const name of ['src/index.mjs', 'src/layout.mjs', 'src/renderer.mjs', 'src/pedigree.mjs', 'schema/pedigree.schema.json']) receipt.sourceFiles[name] = sha(readFileSync(join(packageRoot, name)));
  for (const item of config.cases) for (let attempt = 1; attempt <= item.repetitions; attempt++) {
    const id = item.topology + '-' + item.count + '-' + attempt; const destination = join(output, id); mkdirSync(destination);
    const command = [fileURLToPath(import.meta.url), 'sample', root, item.topology, String(item.count), destination];
    const started = performance.now(); let record;
    try {
      const stdout = execFileSync(process.execPath, command, { encoding: 'utf8', timeout: config.processTimeoutMs, maxBuffer: 1024 * 1024 });
      writeFileSync(join(destination, 'stdout.txt'), stdout, { flag: 'wx' });
      record = JSON.parse(readFileSync(join(destination, 'receipt.json'), 'utf8'));
    } catch (error) {
      writeFileSync(join(destination, 'stderr.txt'), String(error.stderr ?? error.message), { flag: 'wx' });
      record = { topology: item.topology, count: item.count, outcome: 'execution_error', reason: error.message, signal: error.signal ?? null };
    }
    record.coldProcessMs = performance.now() - started; record.attempt = attempt; record.command = [process.execPath, ...command];
    if (config.budgets && !record.expectedRejection) record.budgetChecks = { pipeline: record.pipelineMs <= config.budgets.pipelineMs, processRss: record.maxRssKiB <= config.budgets.maxRssKiB };
    receipt.records.push(record);
    writeFileSync(join(output, 'receipt.json'), json(receipt));
  }
  receipt.finishedAt = new Date().toISOString(); receipt.status = receipt.records.every(record => record.outcome === 'passed' && (!record.budgetChecks || Object.values(record.budgetChecks).every(Boolean))) ? 'passed' : 'failed';
  writeFileSync(join(output, 'receipt.json'), json(receipt));
  console.log(JSON.stringify({ status: receipt.status, samples: receipt.records.length }));
} else throw new Error('Mode must be run or sample');
