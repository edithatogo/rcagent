import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { inventoryDomainProfiles } from '../../../skills/mermaid-diagram-synthesizer/scripts/domain-profile-inventory.mjs';
import { auditSource, runAudit } from '../../../skills/mermaid-diagram-synthesizer/scripts/audit-implementations.mjs';

const repository = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');
const skill = 'skills/mermaid-diagram-synthesizer';
const registryPath = `${skill}/references/domain-profiles.json`;
const auditorPath = `${skill}/scripts/audit-implementations.mjs`;
const helperPath = `${skill}/scripts/domain-profile-inventory.mjs`;
const contractPath = `${skill}/references/domain-profile-contract.md`;

function profileFixture() {
  return {
    schema_version: 1,
    repository: 'edithatogo/rcagent',
    programme_document: 'conductor/tracks/investigation-representations_20261130/clinical-medical-programme-20261231.md',
    programme_registry: 'conductor/tracks/investigation-representations_20261130/clinical-medical-programme.json',
    profiles: [{
      id: 'pedigree', revision: 1, title: 'Synthetic pedigree profile', state: 'planned',
      route: 'new_type', target_runtime: 'Mermaid 13 plugin; compatibility unverified',
      source_basis: [
        { id: 'synthetic-standard', url: 'https://example.invalid/standard', edition: 'Synthetic standard 1',
          role: 'primary', review_status: 'reviewed', corrects: null },
        { id: 'synthetic-correction', url: 'https://example.invalid/correction', edition: 'Synthetic correction 2',
          role: 'correction', review_status: 'reviewed', corrects: 'synthetic-standard' },
      ],
      required_semantics: ['A declared relation preserves both endpoint identities.'],
      unsupported_semantics: ['No inference of a relationship from layout.'],
      acceptance_cases: [{ id: 'preserve-relation', purpose: 'Retain the declared relation through the planned projection.',
        expected: 'preserve', source_refs: ['synthetic-standard', 'synthetic-correction'] }],
    }],
  };
}

test('a valid planned profile inventories metadata without qualifying or executing its acceptance cases', () => {
  const input = profileFixture();
  const original = structuredClone(input);
  const result = inventoryDomainProfiles(input);
  assert.equal(result.status, 'passed');
  assert.equal(result.scope, 'planning_metadata_only');
  assert.equal(result.programme_reference_verification, 'navigation_only');
  assert.equal(result.observed_profiles, 1);
  assert.equal(result.profiles[0].declared_correction_count, 1);
  assert.equal(result.profiles[0].planned_acceptance_cases, 1);
  for (const value of [result, ...result.profiles]) {
    assert.equal(value.execution, 'not_run');
    assert.equal(value.domain_acceptance, 'not_established');
  }
  assert.deepEqual(input, original);
});

test('a source awaiting review stays visible while its planned profile can be inventoried', () => {
  const input = profileFixture();
  input.profiles[0].source_basis[1].review_status = 'metadata_only';
  const result = inventoryDomainProfiles(input);
  assert.equal(result.status, 'passed');
  assert.deepEqual(result.profiles[0].sources_requiring_review, ['synthetic-correction']);
  assert.equal(result.domain_acceptance, 'not_established');
});

for (const [name, change, message] of [
  ['unsupported schema', input => { input.schema_version = 2; }, /schema_version/u],
  ['other repository', input => { input.repository = 'example/other'; }, /repository/u],
  ['wrong programme owner', input => { input.programme_registry = 'conductor/other.json'; }, /programme references/u],
  ['additional qualification assertion', input => { input.domain_qualified = true; }, /fields differ/u],
  ['duplicate current profile', input => { const next = structuredClone(input.profiles[0]); next.revision = 2; input.profiles.push(next); }, /duplicate current profile/u],
  ['missing profile revision', input => { delete input.profiles[0].revision; }, /revision/u],
  ['non-integer revision', input => { input.profiles[0].revision = 1.5; }, /positive safe integer/u],
  ['zero revision', input => { input.profiles[0].revision = 0; }, /positive safe integer/u],
  ['implementation claim in planning state', input => { input.profiles[0].state = 'implemented'; }, /only inventories planned/u],
  ['unrecognised representation route', input => { input.profiles[0].route = 'complete_clinical_engine'; }, /route/u],
  ['missing runtime boundary', input => { input.profiles[0].target_runtime = ''; }, /target_runtime/u],
  ['empty semantics', input => { input.profiles[0].required_semantics = []; }, /required_semantics/u],
  ['duplicate semantics', input => { input.profiles[0].required_semantics.push(input.profiles[0].required_semantics[0]); }, /duplicate entry/u],
  ['missing exclusions', input => { input.profiles[0].unsupported_semantics = []; }, /unsupported_semantics/u],
  ['duplicate source ID', input => { input.profiles[0].source_basis[1].id = 'synthetic-standard'; }, /duplicate source/u],
  ['unresolved correction target', input => { input.profiles[0].source_basis[1].corrects = 'missing-standard'; }, /must reference a primary source/u],
  ['correction targets itself', input => { input.profiles[0].source_basis[1].corrects = 'synthetic-correction'; }, /must reference a primary source/u],
  ['primary source declares a correction relation', input => { input.profiles[0].source_basis[0].corrects = 'synthetic-correction'; }, /only a correction/u],
  ['missing source edition', input => { input.profiles[0].source_basis[0].edition = ''; }, /edition/u],
  ['relative source URL', input => { input.profiles[0].source_basis[0].url = 'standard.html'; }, /absolute HTTPS/u],
  ['unrecognised source review claim', input => { input.profiles[0].source_basis[0].review_status = 'clinically_validated'; }, /review_status/u],
  ['missing acceptance-case source', input => { input.profiles[0].acceptance_cases[0].source_refs = ['other-profile-source']; }, /unknown source ID/u],
  ['duplicate acceptance case', input => { input.profiles[0].acceptance_cases.push(structuredClone(input.profiles[0].acceptance_cases[0])); }, /duplicate acceptance-case/u],
  ['executed result in planned case', input => { input.profiles[0].acceptance_cases[0].result = 'passed'; }, /fields differ/u],
]) {
  test(`domain-profile inventory rejects ${name}`, () => {
    const input = profileFixture();
    change(input);
    const result = inventoryDomainProfiles(input);
    assert.equal(result.status, 'failed');
    assert.match(result.findings.join('\n'), message);
    assert.equal(result.execution, 'not_run');
    assert.equal(result.domain_acceptance, 'not_established');
  });
}

test('invalid containers and an empty profile set produce explicit inventory findings', () => {
  for (const input of [null, [], { ...profileFixture(), profiles: [] }, { ...profileFixture(), profiles: [null] }]) {
    const result = inventoryDomainProfiles(input);
    assert.equal(result.status, 'failed');
    assert.ok(result.findings.length > 0);
  }
});

function auditFixture(t, { legacy = false, registry = profileFixture() } = {}) {
  const root = mkdtempSync(path.join(tmpdir(), 'rcagent-profile-inventory-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  mkdirSync(path.join(root, skill, 'references'), { recursive: true });
  mkdirSync(path.join(root, skill, 'scripts'), { recursive: true });
  writeFileSync(path.join(root, auditorPath), legacy
    ? '// Synthetic historical audit source; no profile inventory is declared.\n'
    : readFileSync(path.join(repository, auditorPath)));
  if (!legacy) {
    writeFileSync(path.join(root, helperPath), readFileSync(path.join(repository, helperPath)));
    writeFileSync(path.join(root, contractPath), readFileSync(path.join(repository, contractPath)));
  }
  if (registry !== null) writeFileSync(path.join(root, registryPath), JSON.stringify(registry));
  return root;
}

test('a historical target without profile support remains not applicable to the new metadata gate', t => {
  const root = auditFixture(t, { legacy: true, registry: null });
  const result = auditSource(root);
  assert.equal(result.profile_inventory.status, 'not_applicable');
  assert.equal(result.profile_inventory.observed_profiles, 0);
  assert.equal(result.profile_inventory.domain_acceptance, 'not_established');
  assert.deepEqual(result.profile_inventory.findings, []);
});

test('a current target declaring profile support must contain its registry', t => {
  const root = auditFixture(t, { registry: null });
  const result = auditSource(root);
  assert.equal(result.profile_inventory.status, 'failed');
  assert.match(result.profile_inventory.findings.join('\n'), /domain-profiles\.json/u);
});

for (const [name, missing] of [['helper', helperPath], ['contract', contractPath]]) {
  test(`current profile source completeness requires the ${name} even with a valid registry`, t => {
    const root = auditFixture(t);
    rmSync(path.join(root, missing));
    const result = auditSource(root);
    assert.equal(result.profile_inventory.status, 'failed');
    assert.ok(result.profile_inventory.findings.some(finding => finding.includes(missing)));
    assert.equal(result.profile_inventory.execution, 'not_run');
    assert.equal(result.profile_inventory.domain_acceptance, 'not_established');
  });
}

test('planned profile evidence is separately hashed and cannot substitute for missing diagram implementations', async t => {
  const root = auditFixture(t);
  const report = await runAudit({ repo: root });
  assert.equal(report.profile_inventory.status, 'passed');
  assert.equal(report.profile_inventory.catalogue_sha256,
    createHash('sha256').update(readFileSync(path.join(root, registryPath))).digest('hex'));
  assert.equal(report.inventory.expected_types, 12);
  assert.equal(report.inventory.status, 'failed');
  assert.equal(report.status, 'incomplete');
  assert.ok(report.source_snapshot.files.some(file => file.path === registryPath));
  assert.ok(Object.values(report.claims).every(value => value === false));
  assert.ok(report.gates.every(gate => gate.status === 'not_run'));
});

test('the audit identifies a different helper source without executing it', async t => {
  const root = auditFixture(t);
  writeFileSync(path.join(root, helperPath), '// Synthetic different helper source.\n');
  const report = await runAudit({ repo: root });
  assert.equal(report.auditor.support_modules.length, 1);
  assert.equal(report.auditor.support_modules[0].matches_target, false);
  assert.equal(report.auditor.matches_target, false);
  assert.ok(report.gates.every(gate => gate.status === 'not_run'));
});

test('the checked-in pedigree profile includes the 2025 NSGC correction bound to its primary source', () => {
  const input = JSON.parse(readFileSync(path.join(repository, registryPath), 'utf8'));
  const inventory = inventoryDomainProfiles(input);
  assert.equal(inventory.status, 'passed', inventory.findings.join('\n'));
  const pedigree = input.profiles.find(profile => profile.id === 'pedigree');
  assert.ok(pedigree, 'The planned pedigree profile is required');
  const correction = pedigree.source_basis.find(source => source.url.includes('10.1002/jgc4.2020'));
  assert.ok(correction, 'NSGC correction DOI 10.1002/jgc4.2020 must remain in the source bundle');
  assert.equal(correction.role, 'correction');
  const corrected = pedigree.source_basis.find(source => source.id === correction.corrects && source.role === 'primary');
  assert.ok(corrected, 'The correction must retain its primary-source binding');
  assert.ok(corrected.url.includes('10.1002/jgc4.1621'),
    'The 2025 correction applies to the 2022 practice resource, DOI 10.1002/jgc4.1621');
  assert.ok(pedigree.acceptance_cases.some(item => item.source_refs.includes(correction.id)),
    'At least one planned acceptance case must explicitly depend on the correction');
});
