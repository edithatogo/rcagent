import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { assertCommandResult, assertConsumerLock, assertPackageFiles, missingLocalLinks } from '../scripts/verify-package.mjs';

const root = new URL('../', import.meta.url);
const contract = JSON.parse(readFileSync(new URL('distribution-contract.json', root), 'utf8'));
const pkg = JSON.parse(readFileSync(new URL('package.json', root), 'utf8'));
const requiredFiles = [
  'LICENSE', 'README.md', 'package.json', 'index.d.ts', 'contract.json', 'distribution-contract.json',
  'schema/pedigree.schema.json', 'src/index.mjs', 'src/detector.mjs', 'src/integration.mjs',
  'scripts/render.mjs', 'scripts/prepare-interpretation-review.mjs', 'docs/distribution.md',
  'docs/clinical-interpretation-exercise.md', 'qualification/interpretation-contract.json',
  'qualification/interpretation-cases.json', 'qualification/expected-readings.json',
];
const inventory = () => ({
  name: '@rcagent/mermaid-clinical-diagrams', bundled: [],
  files: [...requiredFiles, 'examples/basic.mmd'].map(path => ({ path, size: 1 })),
});

test('PED-DIST-001..005 have independent declared obligations and source-only commands', () => {
  assert.equal(contract.contract_id, 'clinical-pedigree-distribution-v1');
  assert.equal(contract.version, 1);
  assert.equal(contract.package_name, '@rcagent/mermaid-clinical-diagrams');
  assert.equal(contract.artifact, 'npm-pack-tarball');
  assert.deepEqual(contract.requirements.map(requirement => requirement.id), [
    'PED-DIST-001', 'PED-DIST-002', 'PED-DIST-003', 'PED-DIST-004', 'PED-DIST-005',
  ]);
  for (const requirement of contract.requirements) assert.ok(requirement.guarantee.length > 30);
  assert.deepEqual(contract.required_files, requiredFiles);
  assert.deepEqual(contract.allowed_directories, ['src', 'schema', 'docs', 'examples', 'qualification']);
  assert.deepEqual(contract.required_directories, ['examples', 'qualification']);
  assert.deepEqual(contract.source_only_files, ['package-lock.json', 'scripts/render-examples.mjs', 'scripts/verify-package.mjs']);
  assert.deepEqual(contract.source_only_directories, ['test', 'node_modules', 'artifacts', 'playwright-report', 'test-results']);
  assert.equal(contract.test_path, 'test/packaged-consumer.test.mjs');
  assert.equal(contract.verifier_path, 'scripts/verify-package.mjs');
  assert.equal(pkg.scripts['test:package'], 'node scripts/verify-package.mjs');
  assert.equal(pkg.scripts['render:examples'], 'node scripts/render-examples.mjs');
  assert.equal(pkg.files.includes('scripts/render-examples.mjs'), false);
  assert.equal(pkg.files.includes('scripts/verify-package.mjs'), false);
  assert.equal(pkg.files.includes('distribution-contract.json'), true);
  assert.equal(pkg.private, true);
  assert.equal(contract.authority.public_release, 'not established by package tests');
  assert.equal(contract.authority.clinical_qualification, 'not established by package tests');
  assert.equal(contract.authority.clinical_data_use, 'not authorised by package tests');
  assert.equal(contract.authority.registry_namespace, 'not assumed');
});

test('pack acceptance rejects each omitted public target and licence', async t => {
  assert.deepEqual(assertPackageFiles(inventory(), contract), inventory().files.map(file => file.path).sort());
  for (const path of requiredFiles) {
    await t.test(path, () => {
      const packed = inventory();
      packed.files = packed.files.filter(file => file.path !== path);
      assert.throws(() => assertPackageFiles(packed, contract), error => error.message.includes(`PACK_MISSING: ${path}`));
    });
  }
});

test('pack acceptance rejects accidental source material, duplicates and undeclared paths', async t => {
  for (const path of ['package-lock.json', 'scripts/render-examples.mjs', 'scripts/verify-package.mjs', 'test/contract.test.mjs', 'node_modules/mermaid/package.json', 'artifacts/receipt.json']) {
    await t.test(path, () => {
      const packed = inventory();
      packed.files.push({ path, size: 1 });
      assert.throws(() => assertPackageFiles(packed, contract), /PACK_SOURCE_ONLY/u);
    });
  }
  const duplicate = inventory();
  duplicate.files.push(duplicate.files[0]);
  assert.throws(() => assertPackageFiles(duplicate, contract), /PACK_DUPLICATE_PATH/u);
  const unknown = inventory();
  unknown.files.push({ path: 'unrelated.txt', size: 1 });
  assert.throws(() => assertPackageFiles(unknown, contract), /PACK_UNDECLARED/u);
  const noExamples = inventory();
  noExamples.files = noExamples.files.filter(file => !file.path.startsWith('examples/'));
  assert.throws(() => assertPackageFiles(noExamples, contract), /PACK_DIRECTORY: examples/u);
});

test('installed documentation links resolve against the tarball, excluding source-only test and Conductor targets', () => {
  const documents = {
    'README.md': '[Guide](docs/distribution.md) [Contract](contract.json#requirements) [Source](https://github.com/edithatogo/rcagent/blob/master/test/example.mjs) [Heading](#heading)',
    'docs/distribution.md': '[Package](../README.md) [Local](#local)',
  };
  assert.deepEqual(missingLocalLinks(documents, ['README.md', 'docs/distribution.md', 'contract.json']), []);
  assert.deepEqual(missingLocalLinks({ 'README.md': '[Tests](test/contract.test.mjs) [Receipt](../../conductor/receipt.md)' }, ['README.md']), [
    { path: 'README.md', href: 'test/contract.test.mjs' },
    { path: 'README.md', href: '../../conductor/receipt.md' },
  ]);
});

test('consumer lock may prune development tools but cannot introduce or change a locked dependency', () => {
  const dependency = { version: '13.0.0', resolved: 'https://registry.npmjs.org/example/-/example-13.0.0.tgz', integrity: 'sha512-example' };
  const source = { packages: { '': {}, 'node_modules/example': dependency, 'node_modules/dev-only': { version: '1.0.0' } } };
  const consumer = { lockfileVersion: 3, packages: { '': {}, 'node_modules/@rcagent/mermaid-clinical-diagrams': { version: pkg.version }, 'node_modules/example': structuredClone(dependency) } };
  assert.doesNotThrow(() => assertConsumerLock(consumer, source, pkg.name));
  for (const key of ['version', 'resolved', 'integrity']) {
    const drift = structuredClone(consumer);
    drift.packages['node_modules/example'][key] = 'different';
    assert.throws(() => assertConsumerLock(drift, source, pkg.name), /CONSUMER_DEPENDENCY_DRIFT/u);
  }
  const added = structuredClone(consumer);
  added.packages['node_modules/unlocked'] = { version: '1.0.0' };
  assert.throws(() => assertConsumerLock(added, source, pkg.name), /CONSUMER_UNDECLARED_DEPENDENCY/u);
});

test('a timeout, signal or spawn failure cannot masquerade as the expected overwrite refusal', () => {
  const ordinaryRefusal = { exitCode: 1, errorCode: null, signal: null, killed: false };
  assert.doesNotThrow(() => assertCommandResult(ordinaryRefusal, 1, 'overwrite'));
  for (const failure of [
    { ...ordinaryRefusal, errorCode: 'ENOENT', exitCode: null },
    { ...ordinaryRefusal, errorCode: 'ERR_CHILD_PROCESS_STDIO_MAXBUFFER' },
    { ...ordinaryRefusal, signal: 'SIGTERM', killed: true },
    { ...ordinaryRefusal, killed: true },
    { ...ordinaryRefusal, exitCode: null },
    { ...ordinaryRefusal, exitCode: 0 },
  ]) assert.throws(() => assertCommandResult(failure, 1, 'overwrite'), /PROCESS_/u);
});
