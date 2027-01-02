import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, readdir, mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { JSDOM } from 'jsdom';

const packageRoot = new URL('../', import.meta.url);
const expectedNames = [
  'adoption-and-fostering.mmd', 'alternative-parentage.mmd', 'assisted-reproduction.mmd',
  'basic.mmd', 'consanguinity.mmd', 'long-labels.mmd', 'multiple-births.mmd',
  'multiple-conditions.mmd', 'multiple-unions.mmd', 'pregnancy-outcomes.mmd',
  'relationship-history.mmd', 'unknown-parent.mmd',
];
const digest = value => createHash('sha256').update(value).digest('hex');

test('example evidence renders the exact reviewed inventory twice and binds every SVG to unchanged source', async () => {
  assert.deepEqual((await readdir(new URL('examples/', packageRoot))).filter(name => name.endsWith('.mmd')).sort(), expectedNames);
  const temporary = await mkdtemp(join(tmpdir(), 'pedigree-evidence-'));
  const output = join(temporary, 'renders');
  try {
    const script = new URL('scripts/render-examples.mjs', packageRoot);
    const execute = args => spawnSync(process.execPath, [script.pathname, ...args], { encoding: 'utf8', timeout: 30000 });
    const result = execute([output]);
    assert.equal(result.status, 0, result.stderr);
    const manifestBytes = await readFile(join(output, 'manifest.json'));
    const manifest = JSON.parse(manifestBytes);
    assert.equal(manifest.status, 'passed');
    assert.deepEqual(manifest.exampleInventory, expectedNames);
    assert.deepEqual(manifest.themes, ['default', 'dark']);
    assert.deepEqual(manifest.totals, { examples: 12, svgRenders: 24, warnings: 0 });
    assert.equal(manifest.runtime.node, process.version);
    assert.equal(manifest.runtime.mermaid, '13.0.0'); assert.equal(manifest.runtime.core, '13.0.0');
    assert.equal(manifest.execution.kind, process.env.GITHUB_ACTIONS === 'true' ? 'github-actions' : 'local');
    if (manifest.execution.kind === 'local') {
      assert.equal(manifest.execution.githubSha, null); assert.equal(manifest.execution.runId, null);
    } else {
      assert.equal(manifest.execution.githubSha, process.env.GITHUB_SHA);
      assert.equal(manifest.execution.runId, process.env.GITHUB_RUN_ID);
    }
    assert.equal(manifest.source.unchanged, true);
    assert.equal(manifest.source.digest, digest(JSON.stringify(manifest.source.files)));
    for (const path of ['src/parser.mjs', 'src/pedigree.mjs', 'src/integration.mjs', 'src/layout.mjs', 'src/renderer.mjs', 'src/standalone.mjs',
      'src/admission.mjs', 'src/annotations.mjs', 'src/glyphs.mjs', 'src/interchange.mjs',
      'schema/pedigree.schema.json', 'package-lock.json', 'package.json', 'contract.json', 'scripts/render-examples.mjs']) {
      assert.ok(manifest.source.files.some(file => file.path === path), `${path} is part of execution identity`);
    }
    for (const file of manifest.source.files) {
      const bytes = await readFile(new URL(file.path, packageRoot));
      assert.equal(file.bytes, bytes.byteLength); assert.equal(file.sha256, digest(bytes));
    }
    const observed = [];
    for (const render of manifest.renders) {
      const input = await readFile(new URL(render.input.path, packageRoot));
      const svg = await readFile(join(output, render.output.path));
      assert.equal(render.input.sha256, digest(input)); assert.equal(render.input.bytes, input.byteLength);
      assert.equal(render.output.sha256, digest(svg)); assert.equal(render.output.bytes, svg.byteLength);
      assert.equal(render.diagramType, 'rcagent-pedigree'); assert.deepEqual(render.warnings, []);
      const document = new JSDOM(svg.toString(), { contentType: 'image/svg+xml' }).window.document;
      const model = JSON.parse(document.querySelector('desc.pedigree-source-metadata').textContent).source;
      assert.equal(render.persons, model.persons.length); assert.equal(render.unions, model.unions.length); assert.equal(render.parentages, model.parentages.length);
      observed.push(`${render.input.path}/${render.theme}`);
    }
    assert.deepEqual(observed, expectedNames.flatMap(name => ['default', 'dark'].map(theme => `examples/${name}/${theme}`)));
    assert.deepEqual((await readdir(output)).sort(), [...manifest.renders.map(render => render.output.path), 'manifest.json'].sort());
    assert.equal(execute([output]).status, 1);
    assert.deepEqual(await readFile(join(output, 'manifest.json')), manifestBytes);
    assert.equal(execute([output, 'extra-argument']).status, 1);
  } finally { await rm(temporary, { recursive: true, force: true }); }
});
