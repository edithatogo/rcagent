import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { assertReleaseDescriptor, assertQualifiedRuns, assertReleaseState, assertReleaseTag, verifyAssetBytes } from '../../../.github/scripts/clinical-pedigree-release.mjs';
import { verifyPackage } from '../scripts/verify-package.mjs';

const descriptor = JSON.parse(readFileSync(new URL('../../../conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/release/release.json', import.meta.url), 'utf8'));
const clone = () => structuredClone(descriptor);
const runs = () => descriptor.qualification.map(run => ({ ...run, head_sha: descriptor.sourceRevision, status: 'completed', conclusion: 'success', event: 'push' }));
const release = () => ({ id: descriptor.release.id, tag_name: descriptor.release.tag, target_commitish: descriptor.sourceRevision, prerelease: true, draft: true, assets: [] });

test('release descriptor pins the source, repository, public beta and exact assets', () => {
  assert.doesNotThrow(() => assertReleaseDescriptor(descriptor));
  for (const [change, diagnostic] of [
    [d => { d.repository = 'unrelated/repository'; }, 'RELEASE_REPOSITORY'],
    [d => { d.sourceRevision = 'master'; }, 'RELEASE_SOURCE'],
    [d => { d.release.tag = 'latest'; }, 'RELEASE_TAG'],
    [d => { d.release.prerelease = false; }, 'RELEASE_BETA'],
    [d => { d.release.notes = '../unreviewed.md'; }, 'RELEASE_NOTES_PATH'],
    [d => { d.package.registryPublishing = true; }, 'REGISTRY_UNAUTHORISED'],
    [d => { d.assets[0].name = '../archive.tgz'; }, 'RELEASE_ASSET_NAME'],
    [d => { d.assets[0].sha256 = 'not-a-digest'; }, 'RELEASE_ASSET_HASH'],
    [d => { d.assets[0].bytes = 0; }, 'RELEASE_ASSET_SIZE'],
    [d => { d.assets.push(d.assets[0]); }, 'RELEASE_ASSET_DUPLICATE'],
    [d => { d.qualification = []; }, 'RELEASE_QUALIFICATION'],
  ]) {
    const changed = clone();
    change(changed);
    assert.throws(() => assertReleaseDescriptor(changed), error => error.message.includes(diagnostic));
  }
});

test('the consumer verifier never ignores a requested downloaded archive', async () => {
  const directory = mkdtempSync(join(tmpdir(), 'pedigree-release-archive-check-'));
  const output = join(directory, 'evidence');
  try {
    await assert.rejects(verifyPackage(output, { inputArchive: join(directory, 'missing-downloaded-archive.tgz') }), /missing-downloaded-archive\.tgz/u);
    const receipt = JSON.parse(readFileSync(join(output, 'distribution-manifest.json'), 'utf8'));
    assert.equal(receipt.status, 'failed');
    assert.match(receipt.error, /missing-downloaded-archive\.tgz/u);
    assert.deepEqual(receipt.commands, []);
  } finally {
    rmSync(directory, { recursive: true });
  }
});

test('qualification admits only the successful source-bound receiving runs', () => {
  assert.doesNotThrow(() => assertQualifiedRuns(descriptor, runs()));
  for (const [field, value] of [['head_sha', '0'.repeat(40)], ['status', 'in_progress'], ['conclusion', 'failure'], ['event', 'pull_request'], ['name', 'Different workflow']]) {
    const changed = runs();
    changed[0][field] = value;
    assert.throws(() => assertQualifiedRuns(descriptor, changed), /RELEASE_RUN_/u);
  }
  assert.throws(() => assertQualifiedRuns(descriptor, runs().slice(1)), /RELEASE_RUN_MISSING/u);
});

test('draft and existing upload checks reject target drift and never replace an asset', () => {
  assert.doesNotThrow(() => assertReleaseState(descriptor, release()));
  const uploaded = release();
  uploaded.assets = descriptor.assets.map(asset => ({ name: asset.name, size: asset.bytes, digest: `sha256:${asset.sha256}` }));
  assert.doesNotThrow(() => assertReleaseState(descriptor, uploaded));
  for (const [field, value] of [['id', 1], ['tag_name', 'wrong'], ['target_commitish', '0'.repeat(40)], ['prerelease', false]]) {
    const changed = release();
    changed[field] = value;
    assert.throws(() => assertReleaseState(descriptor, changed), /RELEASE_STATE_/u);
  }
  const wrongAsset = structuredClone(uploaded);
  wrongAsset.assets[0].digest = `sha256:${'0'.repeat(64)}`;
  assert.throws(() => assertReleaseState(descriptor, wrongAsset), /RELEASE_REMOTE_ASSET/u);
  assert.throws(() => assertReleaseState(descriptor, { ...release(), assets: [{ name: 'unexpected.txt' }] }), /RELEASE_REMOTE_ASSET/u);
});

test('asset checks bind actual bytes and detect missing, truncated or changed originals', () => {
  for (const asset of descriptor.assets) {
    const bytes = readFileSync(new URL(`../../../conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/release/assets/${asset.name}`, import.meta.url));
    assert.doesNotThrow(() => verifyAssetBytes(asset, bytes));
    assert.throws(() => verifyAssetBytes(asset, bytes.subarray(1)), /RELEASE_ASSET_BYTES/u);
    const changed = Buffer.from(bytes);
    changed[0] ^= 1;
    assert.throws(() => verifyAssetBytes(asset, changed), /RELEASE_ASSET_DIGEST/u);
  }
});

test('an existing wrong draft tag is rejected before upload or publication', () => {
  const mutations = [];
  const publishAfterPreflight = tag => {
    assertReleaseTag(descriptor, release(), tag);
    mutations.push('upload', 'publish');
  };
  assert.throws(() => publishAfterPreflight({ type: 'commit', sha: '0'.repeat(40) }), /RELEASE_TAG_SOURCE/u);
  assert.deepEqual(mutations, []);
  assert.doesNotThrow(() => assertReleaseTag(descriptor, release(), null));
  assert.doesNotThrow(() => assertReleaseTag(descriptor, release(), { type: 'commit', sha: descriptor.sourceRevision }));
  assert.throws(() => assertReleaseTag(descriptor, { ...release(), draft: false }, null), /RELEASE_TAG_MISSING/u);
  assert.throws(() => assertReleaseTag(descriptor, release(), { type: 'tag', sha: descriptor.sourceRevision }), /RELEASE_TAG_TYPE/u);
});
