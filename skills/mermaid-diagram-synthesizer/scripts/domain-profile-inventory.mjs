/** Validate planned domain-profile metadata; this never executes or qualifies a diagram. */

const TRACK = 'conductor/tracks/investigation-representations_20261130';
const TOP_LEVEL = ['schema_version', 'repository', 'programme_document', 'programme_registry', 'profiles'];
const PROFILE_FIELDS = ['id', 'revision', 'title', 'state', 'route', 'target_runtime',
  'source_basis', 'required_semantics', 'unsupported_semantics', 'acceptance_cases'];
const SOURCE_FIELDS = ['id', 'url', 'edition', 'role', 'review_status', 'corrects'];
const CASE_FIELDS = ['id', 'purpose', 'expected', 'source_refs'];
const ROUTES = ['new_type', 'native_profile', 'existing_extension', 'deferred'];
const SOURCE_ROLES = ['primary', 'correction', 'implementation'];
const REVIEW_STATES = ['reviewed', 'metadata_only', 'not_reviewed'];
const EXPECTATIONS = ['accept', 'reject', 'preserve', 'render'];
const ID = /^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$/u;

function record(value, fields, location, findings) {
  if (value === null || typeof value !== 'object' || Array.isArray(value)) {
    findings.push(`${location}: expected an object`);
    return false;
  }
  const actual = Object.keys(value).sort();
  const expected = [...fields].sort();
  if (JSON.stringify(actual) !== JSON.stringify(expected)) {
    findings.push(`${location}: fields differ from the versioned planning contract`);
  }
  return true;
}

function text(value, location, findings, maximum = 4096) {
  if (typeof value !== 'string' || !value.trim() || value.length > maximum) {
    findings.push(`${location}: expected nonempty text of at most ${maximum} characters`);
    return false;
  }
  return true;
}

function identifier(value, location, findings) {
  if (!text(value, location, findings, 128)) return false;
  if (!ID.test(value)) {
    findings.push(`${location}: expected a lower-case hyphenated identifier`);
    return false;
  }
  return true;
}

function choice(value, accepted, location, findings) {
  if (!accepted.includes(value)) findings.push(`${location}: expected one of ${accepted.join(', ')}`);
}

function boundedArray(value, location, findings, maximum = 64) {
  if (!Array.isArray(value) || !value.length || value.length > maximum) {
    findings.push(`${location}: expected 1 to ${maximum} entries`);
    return [];
  }
  return value;
}

function textList(value, location, findings, identifiers = false) {
  const entries = boundedArray(value, location, findings);
  const seen = new Set();
  for (const [index, entry] of entries.entries()) {
    const valid = identifiers
      ? identifier(entry, `${location}[${index}]`, findings)
      : text(entry, `${location}[${index}]`, findings);
    if (valid && seen.has(entry)) findings.push(`${location}: duplicate entry ${entry}`);
    if (valid) seen.add(entry);
  }
  return entries;
}

function sourceBasis(value, location, findings) {
  const entries = boundedArray(value, location, findings, 32);
  const sources = new Map();
  for (const [index, source] of entries.entries()) {
    const item = `${location}[${index}]`;
    if (!record(source, SOURCE_FIELDS, item, findings)) continue;
    if (identifier(source.id, `${item}.id`, findings)) {
      if (sources.has(source.id)) findings.push(`${location}: duplicate source ID ${source.id}`);
      else sources.set(source.id, source);
    }
    text(source.edition, `${item}.edition`, findings, 512);
    if (text(source.url, `${item}.url`, findings, 2048)) {
      try {
        if (new URL(source.url).protocol !== 'https:') throw new Error('Expected HTTPS');
      } catch {
        findings.push(`${item}.url: expected an absolute HTTPS source URL`);
      }
    }
    choice(source.role, SOURCE_ROLES, `${item}.role`, findings);
    choice(source.review_status, REVIEW_STATES, `${item}.review_status`, findings);
    if (source.role === 'correction') identifier(source.corrects, `${item}.corrects`, findings);
    else if (source.corrects !== null) findings.push(`${item}.corrects: only a correction may name a corrected source`);
  }
  for (const source of sources.values()) {
    if (source.role === 'correction' && sources.get(source.corrects)?.role !== 'primary') {
      findings.push(`${location}: correction ${source.id} must reference a primary source in the same profile`);
    }
  }
  return sources;
}

function acceptanceCases(value, location, sources, findings) {
  const entries = boundedArray(value, location, findings);
  const seen = new Set();
  for (const [index, item] of entries.entries()) {
    const itemPath = `${location}[${index}]`;
    if (!record(item, CASE_FIELDS, itemPath, findings)) continue;
    if (identifier(item.id, `${itemPath}.id`, findings)) {
      if (seen.has(item.id)) findings.push(`${location}: duplicate acceptance-case ID ${item.id}`);
      seen.add(item.id);
    }
    text(item.purpose, `${itemPath}.purpose`, findings);
    choice(item.expected, EXPECTATIONS, `${itemPath}.expected`, findings);
    const references = textList(item.source_refs, `${itemPath}.source_refs`, findings, true);
    for (const reference of references) {
      if (typeof reference === 'string' && !sources.has(reference)) {
        findings.push(`${itemPath}.source_refs: unknown source ID ${reference}`);
      }
    }
  }
  return entries.length;
}

/** The supplied source reviews are declarations, not independently verified evidence. */
export function inventoryDomainProfiles(document) {
  const findings = [];
  const profiles = [];
  if (record(document, TOP_LEVEL, 'domain_profiles', findings)) {
    if (document.schema_version !== 1) findings.push('domain_profiles.schema_version: expected 1');
    if (document.repository !== 'edithatogo/rcagent') findings.push('domain_profiles.repository: unexpected repository');
    if (document.programme_document !== `${TRACK}/clinical-medical-programme-20261231.md` ||
        document.programme_registry !== `${TRACK}/clinical-medical-programme.json`) {
      findings.push('domain_profiles: programme references differ from the owning Track 18 plan');
    }
    const entries = boundedArray(document.profiles, 'domain_profiles.profiles', findings, 32);
    const seen = new Set();
    for (const [index, profile] of entries.entries()) {
      const location = `domain_profiles.profiles[${index}]`;
      if (!record(profile, PROFILE_FIELDS, location, findings)) continue;
      if (identifier(profile.id, `${location}.id`, findings)) {
        if (seen.has(profile.id)) findings.push(`domain_profiles: duplicate current profile ID ${profile.id}`);
        seen.add(profile.id);
      }
      if (!Number.isSafeInteger(profile.revision) || profile.revision < 1) {
        findings.push(`${location}.revision: expected a positive safe integer`);
      }
      text(profile.title, `${location}.title`, findings, 512);
      if (profile.state !== 'planned') findings.push(`${location}.state: this schema only inventories planned profiles`);
      choice(profile.route, ROUTES, `${location}.route`, findings);
      text(profile.target_runtime, `${location}.target_runtime`, findings, 512);
      const sources = sourceBasis(profile.source_basis, `${location}.source_basis`, findings);
      textList(profile.required_semantics, `${location}.required_semantics`, findings);
      textList(profile.unsupported_semantics, `${location}.unsupported_semantics`, findings);
      const caseCount = acceptanceCases(profile.acceptance_cases, `${location}.acceptance_cases`, sources, findings);
      profiles.push({ id: profile.id, revision: profile.revision, state: profile.state, route: profile.route,
        target_runtime: profile.target_runtime, declared_source_count: sources.size,
        declared_correction_count: [...sources.values()].filter(source => source.role === 'correction').length,
        sources_requiring_review: [...sources.values()].filter(source => source.review_status !== 'reviewed').map(source => source.id),
        planned_acceptance_cases: caseCount, execution: 'not_run', domain_acceptance: 'not_established' });
    }
  }
  return { status: findings.length ? 'failed' : 'passed', scope: 'planning_metadata_only',
    programme_reference_verification: 'navigation_only', observed_profiles: profiles.length, profiles,
    execution: 'not_run', domain_acceptance: 'not_established', findings };
}
