import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { execFile } from 'node:child_process';
import { appendFile, mkdir, readFile, writeFile } from 'node:fs/promises';
import { basename, dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { promisify } from 'node:util';
import { verifyPackage } from '../../packages/mermaid-clinical-diagrams/scripts/verify-package.mjs';

const execute = promisify(execFile);
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const defaultDescriptor = fileURLToPath(new URL('../../conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/release/release.json', import.meta.url));

export function assertReleaseDescriptor(value) {
  assert.equal(value.schemaVersion, 1, 'RELEASE_SCHEMA');
  assert.equal(typeof value.enabled, 'boolean', 'RELEASE_ENABLED');
  assert.equal(value.repository, 'edithatogo/rcagent', 'RELEASE_REPOSITORY');
  assert.match(value.sourceRevision, /^[0-9a-f]{40}$/u, 'RELEASE_SOURCE');
  assert.equal(value.package.name, '@rcagent/mermaid-clinical-diagrams', 'RELEASE_PACKAGE');
  assert.match(value.package.version, /^\d+\.\d+\.\d+$/u, 'RELEASE_VERSION');
  assert.equal(value.package.registryPublishing, false, 'REGISTRY_UNAUTHORISED');
  assert.equal(value.release.tag, `mermaid-clinical-diagrams-v${value.package.version}`, 'RELEASE_TAG');
  assert.equal(value.release.prerelease, true, 'RELEASE_BETA');
  assert.ok(Number.isSafeInteger(value.release.id) && value.release.id > 0, 'RELEASE_ID');
  assert.match(value.release.notes, /^[A-Za-z0-9][A-Za-z0-9._-]*\.md$/u, 'RELEASE_NOTES_PATH');
  assert.equal(value.release.notes, basename(value.release.notes), 'RELEASE_NOTES_PATH');
  assert.ok(Array.isArray(value.assets) && value.assets.length > 0, 'RELEASE_ASSETS');
  assert.equal(new Set(value.assets.map(asset => asset.name)).size, value.assets.length, 'RELEASE_ASSET_DUPLICATE');
  for (const asset of value.assets) {
    assert.match(asset.name, /^[A-Za-z0-9][A-Za-z0-9._-]{1,180}$/u, 'RELEASE_ASSET_NAME');
    assert.match(asset.sha256, /^[0-9a-f]{64}$/u, 'RELEASE_ASSET_HASH');
    assert.ok(Number.isSafeInteger(asset.bytes) && asset.bytes > 0 && asset.bytes <= 10 * 1024 * 1024, 'RELEASE_ASSET_SIZE');
  }
  assert.equal(value.assets.length, 3, 'RELEASE_ASSET_COUNT');
  assert.ok(value.assets.some(asset => asset.name === `rcagent-mermaid-clinical-diagrams-${value.package.version}.tgz`), 'RELEASE_TARBALL');
  assert.ok(value.assets.some(asset => asset.name === 'distribution-manifest.json'), 'RELEASE_MANIFEST');
  assert.ok(value.assets.some(asset => asset.name.endsWith('.zip')), 'RELEASE_REVIEW_ZIP');
  assert.deepEqual(value.qualification.map(run => run.name).sort(), ['Mermaid diagram extensions', 'Quality'], 'RELEASE_QUALIFICATION');
  assert.equal(new Set(value.qualification.map(run => run.id)).size, 2, 'RELEASE_QUALIFICATION');
  for (const run of value.qualification) assert.ok(Number.isSafeInteger(run.id) && run.id > 0, 'RELEASE_QUALIFICATION');
}

export function assertQualifiedRuns(descriptor, runs) {
  for (const expected of descriptor.qualification) {
    const run = runs.find(candidate => candidate.id === expected.id);
    assert.ok(run, 'RELEASE_RUN_MISSING');
    assert.equal(run.name, expected.name, 'RELEASE_RUN_NAME');
    assert.equal(run.head_sha, descriptor.sourceRevision, 'RELEASE_RUN_SOURCE');
    assert.equal(run.status, 'completed', 'RELEASE_RUN_PENDING');
    assert.equal(run.conclusion, 'success', 'RELEASE_RUN_FAILED');
    assert.equal(run.event, 'push', 'RELEASE_RUN_EVENT');
  }
}

export function verifyAssetBytes(asset, bytes) {
  assert.equal(bytes.byteLength, asset.bytes, `RELEASE_ASSET_BYTES: ${asset.name}`);
  assert.equal(hash(bytes), asset.sha256, `RELEASE_ASSET_DIGEST: ${asset.name}`);
}

export function assertReleaseState(descriptor, release) {
  assert.equal(release.id, descriptor.release.id, 'RELEASE_STATE_ID');
  assert.equal(release.tag_name, descriptor.release.tag, 'RELEASE_STATE_TAG');
  assert.equal(release.target_commitish, descriptor.sourceRevision, 'RELEASE_STATE_SOURCE');
  assert.equal(release.prerelease, true, 'RELEASE_STATE_BETA');
  assert.equal(typeof release.draft, 'boolean', 'RELEASE_STATE_DRAFT');
  assert.equal(new Set(release.assets.map(asset => asset.name)).size, release.assets.length, 'RELEASE_REMOTE_ASSET_DUPLICATE');
  for (const asset of release.assets) {
    const expected = descriptor.assets.find(candidate => candidate.name === asset.name);
    assert.ok(expected, `RELEASE_REMOTE_ASSET_UNKNOWN: ${asset.name}`);
    assert.equal(asset.size, expected.bytes, `RELEASE_REMOTE_ASSET_BYTES: ${asset.name}`);
    assert.equal(asset.digest, `sha256:${expected.sha256}`, `RELEASE_REMOTE_ASSET_DIGEST: ${asset.name}`);
  }
}

export function assertReleaseTag(descriptor, release, commit) {
  if (commit === null) {
    assert.equal(release.draft, true, 'RELEASE_TAG_MISSING');
    return;
  }
  assert.equal(commit.type, 'commit', 'RELEASE_TAG_TYPE');
  assert.equal(commit.sha, descriptor.sourceRevision, 'RELEASE_TAG_SOURCE');
}

async function run(mode, descriptorPath, sourceRoot, output) {
  const descriptorBytes = await readFile(descriptorPath);
  const descriptor = JSON.parse(descriptorBytes);
  assertReleaseDescriptor(descriptor);
  if (mode === 'describe') {
    assert.ok(process.env.GITHUB_OUTPUT, 'GITHUB_OUTPUT_REQUIRED');
    await appendFile(process.env.GITHUB_OUTPUT, `source=${descriptor.sourceRevision}\nenabled=${descriptor.enabled}\n`);
    return;
  }
  assert.ok(['verify', 'publish'].includes(mode), 'RELEASE_MODE');
  assert.ok(descriptor.enabled, 'RELEASE_DISABLED');
  await mkdir(output, { recursive: false });
  const receipt = { schemaVersion: 1, status: 'running', mode, startedAt: new Date().toISOString(), descriptorSha256: hash(descriptorBytes), sourceRevision: descriptor.sourceRevision, published: false };
  const command = async (file, args, cwd) => execute(file, args, { cwd, timeout: 120000, maxBuffer: 8 * 1024 * 1024 });
  const gh = async args => command('gh', args);
  const api = async endpoint => JSON.parse((await gh(['api', `repos/${descriptor.repository}/${endpoint}`])).stdout);
  const verifyTag = async release => {
    let tag;
    try {
      tag = await api(`git/ref/tags/${descriptor.release.tag}`);
    } catch (error) {
      // Only an observed missing ref may proceed, and only for a still-draft release.
      if (error.code !== 1 || !/\(HTTP 404\)/u.test(error.stderr ?? '')) throw error;
      assertReleaseTag(descriptor, release, null);
      return;
    }
    const commit = tag.object.type === 'tag' ? (await api(`git/tags/${tag.object.sha}`)).object : tag.object;
    assertReleaseTag(descriptor, release, commit);
  };
  const assetsRoot = join(dirname(descriptorPath), 'assets');
  const archive = descriptor.assets.find(asset => asset.name.endsWith('.tgz'));
  const marker = `<!-- clinical-pedigree-download-verified:${descriptor.sourceRevision}:${archive.sha256} -->`;
  try {
    assert.equal((await command('git', ['rev-parse', 'HEAD'], sourceRoot)).stdout.trim(), descriptor.sourceRevision, 'RELEASE_CHECKOUT_SOURCE');
    assert.equal((await command('git', ['status', '--porcelain', '--untracked-files=no'], sourceRoot)).stdout.trim(), '', 'RELEASE_SOURCE_MODIFIED');
    receipt.automationRevision = (await command('git', ['rev-parse', 'HEAD'])).stdout.trim();
    receipt.automationWorkingTreeClean = (await command('git', ['status', '--porcelain', '--untracked-files=no'])).stdout.trim() === '';
    receipt.verifierSha256 = hash(await readFile(fileURLToPath(import.meta.url)));
    for (const asset of descriptor.assets) verifyAssetBytes(asset, await readFile(join(assetsRoot, asset.name)));
    const manifest = JSON.parse(await readFile(join(assetsRoot, 'distribution-manifest.json')));
    assert.equal(manifest.status, 'passed', 'RELEASE_MANIFEST_STATUS');
    assert.equal(manifest.artifact.sha256, archive.sha256, 'RELEASE_MANIFEST_ARCHIVE');
    assert.equal(manifest.package.version, descriptor.package.version, 'RELEASE_MANIFEST_VERSION');
    assert.equal(manifest.package.private, true, 'REGISTRY_UNAUTHORISED');
    receipt.assets = descriptor.assets;
    let release;
    if (mode === 'publish') {
      assert.equal(process.env.GITHUB_REPOSITORY, descriptor.repository, 'RELEASE_HOST_REPOSITORY');
      assert.equal(process.env.GITHUB_ACTIONS, 'true', 'RELEASE_HOSTED_ONLY');
      assert.equal(process.env.GITHUB_REF, 'refs/heads/master', 'RELEASE_DEFAULT_BRANCH_ONLY');
      assert.ok(['workflow_dispatch', 'workflow_run'].includes(process.env.GITHUB_EVENT_NAME), 'RELEASE_HOST_EVENT');
      assert.ok(process.env.GH_TOKEN, 'RELEASE_TOKEN_REQUIRED');
      const runs = await Promise.all(descriptor.qualification.map(run => api(`actions/runs/${run.id}`)));
      assertQualifiedRuns(descriptor, runs);
      receipt.qualification = runs.map(run => ({ id: run.id, name: run.name, headSha: run.head_sha, status: run.status, conclusion: run.conclusion, url: run.html_url }));
      release = await api(`releases/${descriptor.release.id}`);
      assertReleaseState(descriptor, release);
      receipt.published = !release.draft;
      receipt.releaseUrl = release.html_url;
      await verifyTag(release);
      if (!release.draft && release.assets.length === descriptor.assets.length && release.body?.includes(marker)) {
        receipt.status = 'already_published';
        receipt.published = true;
        receipt.releaseUrl = release.html_url;
        receipt.downloadVerification = 'previous successful workflow recorded in release notes; not rerun';
        return;
      }
    }
    const packageRoot = join(sourceRoot, 'packages/mermaid-clinical-diagrams');
    const reproduced = join(output, 'reproduced');
    await mkdir(reproduced);
    const packed = await command('npm', ['pack', '--offline', '--ignore-scripts', '--json', '--pack-destination', reproduced], packageRoot);
    await writeFile(join(output, 'reproduction.json'), packed.stdout, { flag: 'wx' });
    verifyAssetBytes(archive, await readFile(join(reproduced, archive.name)));
    receipt.reproducibleTarball = 'byte_identical';
    const before = await verifyPackage(join(output, 'before-publication'), { inputArchive: join(assetsRoot, archive.name), sourceDirectory: packageRoot });
    assert.equal(before.inputArtifact.sha256, archive.sha256, 'RELEASE_CONSUMED_ARCHIVE');
    receipt.prePublicationConsumer = { status: before.status, manifest: 'before-publication/distribution-manifest.json', commands: before.commands.length };
    if (mode === 'verify') { receipt.status = 'verified_not_published'; return; }
    await verifyTag(release);
    const missing = descriptor.assets.filter(asset => !release.assets.some(remote => remote.name === asset.name));
    if (missing.length) await gh(['release', 'upload', descriptor.release.tag, ...missing.map(asset => join(assetsRoot, asset.name)), '--repo', descriptor.repository]);
    release = await api(`releases/${descriptor.release.id}`);
    assertReleaseState(descriptor, release);
    assert.equal(release.assets.length, descriptor.assets.length, 'RELEASE_ASSETS_MISSING');
    await verifyTag(release);
    const notesPath = join(dirname(descriptorPath), descriptor.release.notes);
    if (release.draft) {
      receipt.publicationAttempted = true;
      receipt.published = null; // A timed-out write has an unknown outcome until readback.
      await gh(['release', 'edit', descriptor.release.tag, '--repo', descriptor.repository, '--draft=false', '--prerelease', '--latest=false', '--notes-file', notesPath]);
    }
    release = await api(`releases/${descriptor.release.id}`);
    assertReleaseState(descriptor, release);
    receipt.published = !release.draft;
    assert.equal(release.draft, false, 'RELEASE_STILL_DRAFT');
    receipt.published = true;
    receipt.releaseUrl = release.html_url;
    await verifyTag(release);
    const downloads = join(output, 'public-downloads');
    await mkdir(downloads);
    for (const asset of descriptor.assets) {
      const remote = release.assets.find(candidate => candidate.name === asset.name);
      assert.equal(remote.browser_download_url, `https://github.com/${descriptor.repository}/releases/download/${descriptor.release.tag}/${asset.name}`, 'RELEASE_PUBLIC_URL');
      // No token: this verifies ordinary public access, including GitHub's download redirect.
      const response = await fetch(remote.browser_download_url, { signal: AbortSignal.timeout(60000) });
      assert.equal(response.status, 200, `RELEASE_PUBLIC_DOWNLOAD: ${asset.name}`);
      const chunks = [];
      let size = 0;
      for await (const chunk of response.body) {
        size += chunk.byteLength;
        assert.ok(size <= asset.bytes, 'RELEASE_DOWNLOAD_SIZE_LIMIT');
        chunks.push(chunk);
      }
      const bytes = Buffer.concat(chunks);
      verifyAssetBytes(asset, bytes);
      await writeFile(join(downloads, asset.name), bytes, { flag: 'wx' });
    }
    const after = await verifyPackage(join(output, 'after-publication'), { inputArchive: join(downloads, archive.name), sourceDirectory: packageRoot });
    assert.equal(after.inputArtifact.sha256, archive.sha256, 'RELEASE_DOWNLOADED_CONSUMER');
    receipt.postPublicationConsumer = { status: after.status, manifest: 'after-publication/distribution-manifest.json', commands: after.commands.length, installation: 'actual anonymously downloaded tarball' };
    const runUrl = `https://github.com/${descriptor.repository}/actions/runs/${process.env.GITHUB_RUN_ID}`;
    const notes = `${await readFile(notesPath, 'utf8')}\n## Public download verification\n\nAll three public downloads matched the recorded sizes and SHA-256 digests. The downloaded tarball passed the existing isolated installed-consumer gate, including strict types, native registration, both CLIs and synthetic review preparation. [Execution receipt](${runUrl}).\n\n${marker}\n`;
    const verifiedNotes = join(output, 'verified-release-notes.md');
    await writeFile(verifiedNotes, notes, { flag: 'wx' });
    await gh(['release', 'edit', descriptor.release.tag, '--repo', descriptor.repository, '--notes-file', verifiedNotes]);
    receipt.status = 'published_and_download_verified';
    receipt.workflowRunUrl = runUrl;
  } catch (error) {
    receipt.status = 'failed';
    receipt.error = error instanceof Error ? error.message : String(error);
    throw error;
  } finally {
    receipt.completedAt = new Date().toISOString();
    await writeFile(join(output, 'release-receipt.json'), `${JSON.stringify(receipt, null, 2)}\n`, { flag: 'wx' });
    if (process.env.GITHUB_STEP_SUMMARY) await appendFile(process.env.GITHUB_STEP_SUMMARY, `## Clinical pedigree release\n\n- Source: \`${descriptor.sourceRevision}\`\n- State: **${receipt.status}**\n- Published: ${receipt.published}\n- Receipt: \`release-receipt.json\` in this run's artifact.\n`);
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const [mode, sourceRoot = '.', output = 'clinical-pedigree-release', ...extra] = process.argv.slice(2);
  if (extra.length) throw new Error('Usage: clinical-pedigree-release.mjs describe|verify|publish [qualified-source-root] [new-evidence-directory]');
  await run(mode, defaultDescriptor, resolve(sourceRoot), resolve(output)).catch(error => {
    console.error(error instanceof Error ? error.message : String(error));
    process.exitCode = 1;
  });
}
