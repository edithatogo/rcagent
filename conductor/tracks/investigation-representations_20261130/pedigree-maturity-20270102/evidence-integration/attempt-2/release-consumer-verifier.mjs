import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { execFile } from 'node:child_process';
import { mkdir, mkdtemp, readFile, realpath, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join, posix, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { promisify } from 'node:util';

const execute = promisify(execFile);
const sourcePackageRoot = fileURLToPath(new URL('../', import.meta.url));
const hash = (bytes, algorithm = 'sha256', encoding = 'hex') => createHash(algorithm).update(bytes).digest(encoding);
const readJson = async path => JSON.parse(await readFile(path, 'utf8'));

/** Check actual npm pack output; a declaration cannot make an omitted file pass. */
export function assertPackageFiles(packed, contract) {
  assert.equal(packed.name, contract.package_name, 'PACK_PACKAGE_ID');
  assert.ok(Array.isArray(packed.files) && packed.files.length > 0, 'PACK_EMPTY');
  assert.deepEqual(packed.bundled, [], 'PACK_BUNDLED_DEPENDENCIES');
  const files = new Set(packed.files.map(file => file.path));
  assert.equal(files.size, packed.files.length, 'PACK_DUPLICATE_PATH');
  for (const path of files) {
    assert.ok(typeof path === 'string' && path === posix.normalize(path) && !path.startsWith('../') && !posix.isAbsolute(path), `PACK_PATH: ${path}`);
    assert.ok(!contract.source_only_files.includes(path), `PACK_SOURCE_ONLY: ${path}`);
    assert.ok(!contract.source_only_directories.some(dir => path === dir || path.startsWith(`${dir}/`)), `PACK_SOURCE_ONLY: ${path}`);
    assert.ok(contract.required_files.includes(path) || contract.allowed_directories.some(dir => path.startsWith(`${dir}/`)), `PACK_UNDECLARED: ${path}`);
  }
  for (const path of contract.required_files) assert.ok(files.has(path), `PACK_MISSING: ${path}`);
  for (const dir of contract.required_directories) assert.ok([...files].some(path => path.startsWith(`${dir}/`)), `PACK_DIRECTORY: ${dir}`);
  return [...files].sort();
}

/** Resolve local links against the artifact inventory, never the source checkout. */
export function missingLocalLinks(documents, files) {
  const available = new Set(files);
  const missing = [];
  for (const [path, contents] of Object.entries(documents)) {
    for (const match of contents.matchAll(/\[[^\]]*\]\(([^)]+)\)/gu)) {
      const href = match[1].split('#')[0];
      if (!href || /^[a-z][a-z0-9+.-]*:/iu.test(href)) continue;
      const target = posix.normalize(posix.join(posix.dirname(path), href));
      if (!available.has(target)) missing.push({ path, href });
    }
  }
  return missing;
}

/** Npm may prune the seeded lock, but may not resolve a different dependency. */
export function assertConsumerLock(consumerLock, sourceLock, packageName) {
  assert.equal(consumerLock.lockfileVersion, 3, 'CONSUMER_LOCK_FORMAT');
  for (const [path, entry] of Object.entries(consumerLock.packages)) {
    if (!path || path === `node_modules/${packageName}`) continue;
    const expected = sourceLock.packages[path];
    assert.ok(expected, `CONSUMER_UNDECLARED_DEPENDENCY: ${path}`);
    for (const key of ['version', 'resolved', 'integrity']) {
      assert.equal(entry[key], expected[key], `CONSUMER_DEPENDENCY_DRIFT: ${path} ${key}`);
    }
  }
}

function canonicalMetadata(svg) {
  const match = /<desc\b[^>]*class="pedigree-source-metadata"[^>]*>([\s\S]*?)<\/desc>/u.exec(svg);
  assert.ok(match, 'SVG_CANONICAL_METADATA');
  const entities = { '&amp;': '&', '&quot;': '"', '&apos;': "'", '&lt;': '<', '&gt;': '>' };
  return JSON.parse(match[1].replace(/&(?:amp|quot|apos|lt|gt);/gu, entity => entities[entity]));
}

/** A signal, timeout or spawn failure can never satisfy an expected exit code. */
export function assertCommandResult(result, expectedExit, name) {
  assert.equal(result.errorCode, null, `${name}: PROCESS_ERROR`);
  assert.equal(result.signal, null, `${name}: PROCESS_SIGNAL`);
  assert.equal(result.killed, false, `${name}: PROCESS_KILLED`);
  assert.equal(result.exitCode, expectedExit, `${name}: PROCESS_EXIT`);
}

async function identities(root, paths) {
  return Promise.all(paths.map(async path => {
    const bytes = await readFile(join(root, path));
    return { path, bytes: bytes.byteLength, sha256: hash(bytes) };
  }));
}

export async function verifyPackage(destination = 'artifacts/distribution', { inputArchive, sourceDirectory = sourcePackageRoot } = {}) {
  const packageRoot = resolve(sourceDirectory);
  const output = resolve(destination);
  await mkdir(dirname(output), { recursive: true });
  await mkdir(output); // Existing evidence is never reused or overwritten.
  const commands = [];
  const receipt = { schemaVersion: 1, contract: 'clinical-pedigree-distribution-v1', status: 'running', startedAt: new Date().toISOString(), commands };
  let consumer;
  const run = async (name, file, args, cwd, expectedExit = 0) => {
    let result;
    try {
      result = { ...await execute(file, args, { cwd, timeout: 120000, maxBuffer: 4 * 1024 * 1024 }), exitCode: 0, errorCode: null, signal: null, killed: false };
    } catch (error) {
      result = { stdout: error.stdout ?? '', stderr: error.stderr ?? '', exitCode: typeof error.code === 'number' ? error.code : null,
        errorCode: typeof error.code === 'string' ? error.code : null, signal: error.signal ?? null, killed: error.killed ?? false, error: error.message };
    }
    const log = `${String(commands.length + 1).padStart(2, '0')}-${name}.json`;
    const record = { name, executable: file, args, cwd, exitCode: result.exitCode, errorCode: result.errorCode, signal: result.signal, killed: result.killed, expectedExit, log };
    await writeFile(join(output, log), `${JSON.stringify({ ...record, stdout: result.stdout, stderr: result.stderr, error: result.error }, null, 2)}\n`, { flag: 'wx' });
    commands.push(record);
    assertCommandResult(result, expectedExit, `${name}; see ${log}. Offline installation requires the cache populated by npm ci --ignore-scripts`);
    return result;
  };
  try {
    const pkg = await readJson(join(packageRoot, 'package.json'));
    const contract = await readJson(join(packageRoot, 'distribution-contract.json'));
    const sourceLock = await readJson(join(packageRoot, 'package-lock.json'));
    assert.equal(pkg.name, contract.package_name);
    assert.equal(pkg.version, sourceLock.version);
    assert.equal(pkg.version, sourceLock.packages[''].version);
    assert.equal(pkg.private, true, 'Package acceptance does not authorise registry publication');
    const supplied = inputArchive === undefined ? undefined : await readFile(resolve(inputArchive));
    const packedResult = await run('npm-pack', 'npm', ['pack', '--offline', '--ignore-scripts', '--json', '--pack-destination', output, ...(inputArchive === undefined ? [] : [resolve(inputArchive)])], packageRoot);
    const packedInventory = JSON.parse(packedResult.stdout);
    assert.equal(packedInventory.length, 1);
    const packed = packedInventory[0];
    assert.equal(packed.version, pkg.version, 'PACK_VERSION');
    assert.equal(packed.filename, `rcagent-mermaid-clinical-diagrams-${pkg.version}.tgz`, 'PACK_FILENAME');
    const files = assertPackageFiles(packed, contract);
    const tarball = join(output, packed.filename);
    const tarBytes = await readFile(tarball);
    if (supplied !== undefined) {
      assert.deepEqual(tarBytes, supplied, 'PACK_INPUT_ARCHIVE_DRIFT');
      receipt.inputArtifact = { bytes: supplied.byteLength, sha256: hash(supplied), consumption: 'actual supplied archive, copied by npm pack without byte changes' };
    }
    assert.equal(packed.integrity, `sha512-${hash(tarBytes, 'sha512', 'base64')}`, 'PACK_INTEGRITY');
    const sourcePaths = [...new Set([...files, 'package-lock.json', 'scripts/verify-package.mjs', 'test/packaged-consumer.test.mjs', 'test/fixtures/packed-consumer.mjs', 'test/types/consumer.mts'])].sort();
    const before = await identities(packageRoot, sourcePaths);
    consumer = await mkdtemp(join(tmpdir(), 'pedigree-packed-consumer-'));
    const tarSpec = `file:${tarball}`;
    const consumerPackage = {
      name: 'pedigree-packed-consumer', version: '0.0.0', private: true, type: 'module',
      dependencies: { [pkg.name]: tarSpec, ...pkg.peerDependencies },
      devDependencies: { typescript: pkg.devDependencies.typescript },
    };
    const lock = structuredClone(sourceLock);
    lock.name = consumerPackage.name;
    lock.version = consumerPackage.version;
    lock.packages[''] = consumerPackage;
    lock.packages[`node_modules/${pkg.name}`] = {
      version: pkg.version, resolved: tarSpec, integrity: packed.integrity,
      license: pkg.license, engines: pkg.engines, peerDependencies: pkg.peerDependencies,
    };
    await writeFile(join(consumer, 'package.json'), `${JSON.stringify(consumerPackage, null, 2)}\n`);
    await writeFile(join(consumer, 'package-lock.json'), `${JSON.stringify(lock, null, 2)}\n`);
    await run('consumer-lock', 'npm', ['install', '--package-lock-only', '--offline', '--ignore-scripts', '--no-audit', '--no-fund'], consumer);
    const consumerLock = await readJson(join(consumer, 'package-lock.json'));
    assertConsumerLock(consumerLock, sourceLock, pkg.name);
    await run('consumer-install', 'npm', ['ci', '--offline', '--ignore-scripts', '--no-audit', '--no-fund'], consumer);
    const installed = join(consumer, 'node_modules', pkg.name);
    assert.equal(await realpath(installed), installed, 'The consumer must contain the installed tarball, not a source symlink');
    const installedFiles = await identities(installed, files);
    assert.deepEqual(installedFiles, before.filter(file => files.includes(file.path)), 'PACK_SOURCE_CONTENT_DRIFT');
    const documents = Object.fromEntries(await Promise.all(files.filter(path => path.endsWith('.md')).map(async path => [path, await readFile(join(installed, path), 'utf8')])));
    assert.deepEqual(missingLocalLinks(documents, files), [], 'PACK_DOCUMENTATION_LINKS');
    const versions = Object.fromEntries(await Promise.all(['mermaid', '@mermaid-js/core', 'typescript'].map(async name => [name, (await readJson(join(consumer, 'node_modules', name, 'package.json'))).version])));
    assert.deepEqual(versions, { mermaid: pkg.peerDependencies.mermaid, '@mermaid-js/core': pkg.peerDependencies['@mermaid-js/core'], typescript: pkg.devDependencies.typescript });
    await writeFile(join(consumer, 'consumer.mjs'), await readFile(join(packageRoot, 'test/fixtures/packed-consumer.mjs')));
    const consumerResult = JSON.parse((await run('public-consumer', process.execPath, ['consumer.mjs', pkg.version], consumer)).stdout);
    await writeFile(join(consumer, 'consumer.mts'), await readFile(join(packageRoot, 'test/types/consumer.mts')));
    await run('public-types', process.execPath, [join(consumer, 'node_modules/typescript/bin/tsc'), '--ignoreConfig', '--noEmit', '--strict', '--noUncheckedIndexedAccess', '--exactOptionalPropertyTypes', '--target', 'ES2022', '--module', 'NodeNext', '--moduleResolution', 'NodeNext', 'consumer.mts'], consumer);
    const example = join(installed, 'examples/basic.mmd');
    const cliOutput = join(output, 'standalone-cli.svg');
    const cliArgs = [join(installed, 'scripts/render.mjs'), example, cliOutput];
    await run('standalone-cli', process.execPath, cliArgs, consumer);
    const cliSvg = await readFile(cliOutput, 'utf8');
    assert.deepEqual(canonicalMetadata(cliSvg).source, consumerResult.document);
    const refusal = await run('standalone-cli-overwrite-refused', process.execPath, cliArgs, consumer, 1);
    assert.match(refusal.stderr, /EEXIST/u, 'CLI overwrite refusal must identify the existing file');
    assert.equal(await readFile(cliOutput, 'utf8'), cliSvg, 'CLI_OVERWRITE');
    const mermaidPackage = await readJson(join(consumer, 'node_modules/mermaid/package.json'));
    const native = await run('native-mermaid-cli', process.execPath, [join(consumer, 'node_modules/mermaid', mermaidPackage.bin.mermaid), 'render', example, '--format', 'svg', '--plugin', pkg.name], consumer);
    assert.deepEqual(canonicalMetadata(native.stdout).source, consumerResult.document);
    await writeFile(join(output, 'native-mermaid-cli.svg'), native.stdout, { flag: 'wx' });
    const reviewDirectory = join(output, 'interpretation-preparation');
    await run('installed-review-preparation', process.execPath, [join(installed, 'scripts/prepare-interpretation-review.mjs'), reviewDirectory], consumer);
    const reviewBytes = await readFile(join(reviewDirectory, 'receipt.json'));
    const review = JSON.parse(reviewBytes.toString('utf8'));
    assert.equal(review.status, 'prepared');
    assert.equal(review.contractId, 'pedigree-interpretation-review-v1');
    assert.equal(review.package.version, pkg.version);
    assert.deepEqual(review.totals, { cases: 8, questions: 26, svgRenders: 16, warnings: 0 });
    assert.deepEqual(review.evidence, { preparation: 'executed_native_rendering_only', readerObservations: 'none_collected', clinicalQualification: 'not_established', deploymentApproval: 'not_granted', patientDataAuthority: 'not_granted' });
    assert.equal(review.renders.length, 16);
    const reviewCases = (await readJson(join(installed, 'qualification/interpretation-cases.json'))).cases.map(item => item.id);
    assert.deepEqual(review.renders.map(render => `${render.caseId}:${render.theme}`).sort(), reviewCases.flatMap(id => [`${id}:default`, `${id}:dark`]).sort());
    for (const artifact of review.artifacts) {
      assert.equal(posix.basename(artifact.path), artifact.path, 'Review artifact paths must stay in their output directory');
      const bytes = await readFile(join(reviewDirectory, artifact.path));
      assert.equal(bytes.byteLength, artifact.bytes);
      assert.equal(hash(bytes), artifact.sha256);
    }
    assert.deepEqual(await identities(packageRoot, sourcePaths), before, 'Source changed while the artifact was checked');
    Object.assign(receipt, {
      status: 'passed', completedAt: new Date().toISOString(),
      package: { name: pkg.name, version: pkg.version, installedVersion: consumerResult.installedVersion, private: pkg.private },
      runtime: { node: process.version, ...versions },
      artifact: { filename: packed.filename, bytes: tarBytes.byteLength, sha256: hash(tarBytes), integrity: packed.integrity, files: installedFiles },
      source: { algorithm: 'sha256', files: before, digest: hash(JSON.stringify(before)), unchanged: true, authority: 'content identities; Git receiving ancestry and release state are verified separately' },
      verifier: { sha256: hash(await readFile(fileURLToPath(import.meta.url))), authority: 'executed verifier identity, which may be newer than the qualified package source' },
      consumer: { isolated: true, installation: 'offline npm ci with disabled lifecycle scripts', dependencyLockSha256: hash(JSON.stringify(consumerLock)), publicExports: consumerResult.publicExports, renders: consumerResult.renders, strictTypes: 'passed', standaloneCli: 'passed', overwriteRefusal: 'passed', nativeMermaidCli: 'passed', documentationLinks: 'passed',
        reviewPreparation: { receipt: 'interpretation-preparation/receipt.json', sha256: hash(reviewBytes), status: review.status, ...review.totals, evidence: review.evidence } },
      authority: contract.authority,
    });
    console.log(`Verified packed ${pkg.name}@${pkg.version}; artifact and receipt: ${output}`);
  } catch (error) {
    Object.assign(receipt, { status: 'failed', completedAt: new Date().toISOString(), error: error instanceof Error ? error.message : 'Package verification failed' });
    throw error;
  } finally {
    await writeFile(join(output, 'distribution-manifest.json'), `${JSON.stringify(receipt, null, 2)}\n`, { flag: 'wx' });
    if (consumer) await rm(consumer, { recursive: true, force: true });
  }
  return receipt;
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const [destination, ...extra] = process.argv.slice(2);
  if (extra.length) {
    console.error('Usage: npm run test:package -- [new-output-directory]');
    process.exitCode = 2;
  } else {
    await verifyPackage(destination).catch(error => {
      console.error(error instanceof Error ? error.message : 'Package verification failed');
      process.exitCode = 1;
    });
  }
}
