import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { resolve, join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { prepareGraphicalSvg } from './stimulus-transform.mjs';

const [sourceArgument, expectedRevision, outputArgument] = process.argv.slice(2);
assert.match(expectedRevision ?? '', /^[0-9a-f]{40}$/u);
const root = resolve(sourceArgument); const output = resolve(outputArgument);
const packageRoot = join(root, 'packages/mermaid-clinical-diagrams');
const require = createRequire(join(packageRoot, 'package.json'));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const json = value => JSON.stringify(value, null, 2) + '\n';
const readJson = async url => JSON.parse(await readFile(url, 'utf8'));
const instrument = await readJson(new URL('./instrument-v2.json', import.meta.url));
const allocation = await readJson(new URL('./allocation-v2.json', import.meta.url));
await mkdir(output, { recursive: false });
const receipt = { schemaVersion: 1, instrumentId: instrument.instrumentId, status: 'preparing', sourceRevision: expectedRevision, startedAt: new Date().toISOString(), readerAdmission: 'blocked_until_asset_freeze_and_independent_review', records: [], artifacts: [] };
const emit = async (path, bytes) => { await writeFile(join(output, path), bytes, { flag: 'wx' }); receipt.artifacts.push({ path, bytes: Buffer.byteLength(bytes), sha256: hash(bytes) }); };
try {
  assert.equal(execFileSync('git', ['rev-parse', 'HEAD'], { cwd: root, encoding: 'utf8' }).trim(), expectedRevision);
  assert.equal(execFileSync('git', ['status', '--porcelain', '--untracked-files=no'], { cwd: root, encoding: 'utf8' }).trim(), '');
  const api = await import(pathToFileURL(join(packageRoot, 'src/index.mjs')).href);
  const { createMermaid } = await import(pathToFileURL(require.resolve('mermaid')).href);
  const { JSDOM } = require('jsdom');
  const mermaid = createMermaid(); await api.registerClinicalDiagrams(mermaid);
  receipt.runtime = { node: process.version, mermaid: require('mermaid/package.json').version, inkscape: execFileSync('inkscape', ['--version'], { encoding: 'utf8' }).trim() };
  for (const directory of ['native', 'graphical', 'reading', 'canonical', 'readers']) await mkdir(join(output, directory));
  for (const item of instrument.cases) {
    const native = await api.renderStandalonePedigree(mermaid, 'heldout-' + item.id, item.source, 'default');
    assert.equal(native.warnings.length, 0, 'Native preparation warnings require separate review');
    assert.equal(native.document.persons.length, item.authoredPersonCount);
    const dom = new JSDOM(native.svg, { contentType: 'image/svg+xml' });
    const svg = dom.window.document.querySelector('svg');
    const { graphicalSvg, readingText, nativeViewBox, graphicalViewBox, cropSource } = prepareGraphicalSvg(svg);
    await emit('native/' + item.id + '.svg', native.svg);
    await emit('reading/' + item.id + '.txt', readingText);
    await emit('canonical/' + item.id + '.json', api.serializePedigree(native.document));
    await emit('graphical/' + item.id + '.svg', graphicalSvg);
    const pngPath = join(output, 'graphical', item.id + '.png');
    const command = ['--export-type=png', '--export-filename=' + pngPath, '--export-width=1800', '--export-background=white', '--export-background-opacity=1', join(output, 'graphical', item.id + '.svg')];
    const rasterStartedAt = new Date().toISOString();
    const raster = spawnSync('inkscape', command, { encoding: 'utf8', timeout: 30000, maxBuffer: 1024 * 1024 });
    await emit('graphical/' + item.id + '-raster.stdout.txt', raster.stdout ?? '');
    await emit('graphical/' + item.id + '-raster.stderr.txt', raster.stderr ?? '');
    await emit('graphical/' + item.id + '-raster-receipt.json', json({ command: ['inkscape', ...command], startedAt: rasterStartedAt, completedAt: new Date().toISOString(), exitCode: raster.status, signal: raster.signal, error: raster.error?.message ?? null }));
    if (raster.error) throw raster.error;
    assert.equal(raster.status, 0, 'Raster command did not complete successfully');
    const rawPng = await readFile(pngPath);
    await emit('native/' + item.id + '-raster-original.png', rawPng);
    const chunks = [rawPng.subarray(0, 8)]; const dropped = []; const originalImageChunks = []; let offset = 8;
    assert.equal(rawPng.subarray(0, 8).toString('hex'), '89504e470d0a1a0a');
    while (offset < rawPng.length) {
      const length = rawPng.readUInt32BE(offset); const end = offset + length + 12; const type = rawPng.subarray(offset + 4, offset + 8).toString('ascii');
      assert.ok(end <= rawPng.length);
      if (type === 'IDAT') originalImageChunks.push(rawPng.subarray(offset, end));
      if (['tEXt', 'zTXt', 'iTXt', 'eXIf'].includes(type)) dropped.push(type); else chunks.push(rawPng.subarray(offset, end));
      offset = end;
    }
    const png = Buffer.concat(chunks); await writeFile(pngPath, png);
    const imageDataSha256 = hash(Buffer.concat(originalImageChunks));
    assert.equal(hash(Buffer.concat(chunks.slice(1).filter(chunk => chunk.subarray(4, 8).toString('ascii') === 'IDAT'))), imageDataSha256);
    receipt.artifacts.push({ path: 'graphical/' + item.id + '.png', bytes: png.length, sha256: hash(png) });
    receipt.records.push({ caseId: item.id, diagramType: native.diagramType, warnings: native.warnings, canonicalSha256: hash(json(native.document)), pngSha256: hash(png), originalRasterSha256: hash(rawPng), imageDataSha256, pngWidth: png.readUInt32BE(16), pngHeight: png.readUInt32BE(20), droppedMetadataChunks: dropped, idatUnchanged: true, nativeViewBox, graphicalViewBox, cropSource, graphicalTransform: 'Removed designated reading group and nonvisual metadata; retained native width and ended canvas at actual native reading-heading y; diagram labels/legend retained', rasterCommand: ['inkscape', ...command] });
    dom.window.close();
  }
  const prompt = await readFile(new URL('./reader-prompt.md', import.meta.url), 'utf8');
  for (const reader of allocation.readers) {
    const directory = join(output, 'readers', reader.readerId); await mkdir(directory);
    const manifest = { schemaVersion: 1, instrumentId: instrument.instrumentId, readerId: reader.readerId, readerAdmission: 'blocked_until_coordinator_freezes_all_assets', cases: [] };
    for (const assigned of reader.assignments) {
      const item = instrument.cases.find(candidate => candidate.id === assigned.caseId); const files = [];
      const requested = assigned.modality === 'canonical-text' ? [['canonical', '.json']] : [['graphical', '.png'], ...(assigned.modality === 'image-plus-reading' ? [['reading', '.txt']] : [])];
      for (const [directoryName, suffix] of requested) {
        const name = item.id + suffix; const bytes = await readFile(join(output, directoryName, name));
        await writeFile(join(directory, name), bytes, { flag: 'wx' }); files.push({ name, sha256: hash(bytes), bytes: bytes.length });
      }
      manifest.cases.push({ caseId: item.id, modality: assigned.modality, files, questions: item.questions });
    }
    await writeFile(join(directory, 'manifest.json'), json(manifest), { flag: 'wx' });
    await writeFile(join(directory, 'reader-prompt.md'), prompt, { flag: 'wx' });
  }
  receipt.status = 'prepared_not_admitted';
} catch (error) {
  receipt.status = 'failed'; receipt.error = error.message; receipt.stderr = String(error.stderr ?? '');
  process.exitCode = 1;
} finally {
  receipt.completedAt = new Date().toISOString();
  await writeFile(join(output, 'preparation-receipt.json'), json(receipt), { flag: 'wx' });
  console.log(JSON.stringify({ status: receipt.status, casesPrepared: receipt.records.length }));
}
