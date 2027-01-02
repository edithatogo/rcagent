import profile from '../qualification/notation-profile-v1.json' with { type: 'json' };
import { validatePedigree } from './pedigree.mjs';

/** @typedef {import('../index.d.ts').PedigreeConformanceState} ConformanceState */
/** @typedef {import('../index.d.ts').PedigreeConformanceResult} ConformanceResult */
/** @type {Map<string, import('../index.d.ts').PedigreePerson['displaySymbol']>} */
const identitySymbols = new Map([
  ['man', 'square'], ['boy', 'square'], ['trans man', 'square'],
  ['woman', 'circle'], ['girl', 'circle'], ['trans woman', 'circle'],
  ['nonbinary', 'diamond'], ['non-binary', 'diamond'], ['gender diverse', 'diamond'],
]);
const assignedSexTerms = new Set(['male', 'female', 'unassigned', 'amab', 'afab', 'uaab']);
const outcomes = {
  ongoing: 'P', 'live-birth': 'ordinary person glyph', stillbirth: 'ordinary glyph, slash and SB',
  'spontaneous-loss': 'unslashed triangle', termination: 'slashed triangle', ectopic: 'slashed triangle and ECT', unknown: 'no inferred outcome glyph',
};
/** @param {unknown} value */
const normal = value => {
  if (typeof value !== 'string') throw new TypeError('A reported identity observation requires text');
  return value.trim().toLowerCase();
};
/** @param {import('../index.d.ts').PedigreeObservation | undefined} value */
const suppliedState = value => value?.status === 'reported' ? value.value : value?.status ?? 'not-recorded';

/** Nondestructive, bounded source assessment; this does not inspect a rendered SVG.
 * @param {unknown} input
 * @param {import('../index.d.ts').PedigreeConformanceOptions} [options]
 * @returns {ConformanceResult}
 */
export function assessPedigreeConformance(input, options = {}) {
  if (options === null || typeof options !== 'object' || Array.isArray(options)
    || ![Object.prototype, null].includes(Object.getPrototypeOf(options))) throw new TypeError('Conformance options must be a plain object');
  for (const key of Object.keys(options)) if (!['profile', 'probandConditionId', 'admission'].includes(key)) throw new TypeError(`Unsupported conformance option ${key}`);
  const profileId = Object.hasOwn(options, 'profile') ? options.profile : 'nsgc-2025corr-assertions-v1';
  if (profileId === undefined || !profile.profiles.includes(profileId)) throw new TypeError('Unsupported conformance profile');
  const profileVersion = profile.version;
  if (profileVersion !== '1.0.0') throw new TypeError('Unsupported conformance profile version');
  const validation = validatePedigree(input, { ...(options.admission === undefined ? {} : { admission: options.admission }), operation: 'validate' });
  /** @type {import('../index.d.ts').PedigreeConformanceFinding[]} */
  const results = [];
  /** @param {string} id @param {string} path @param {ConformanceState} state
   * @param {string} expected @param {unknown} observed @param {string} reason
   */
  const add = (id, path, state, expected, observed, reason) => {
    const rule = profile.rules.find(item => item.id === id);
    if (!rule) throw new TypeError('Unregistered conformance requirement');
    const source = Object.entries(profile.sources).find(([key]) => key === rule.sourceId)?.[1];
    if (!source) throw new TypeError('Unregistered conformance source');
    results.push({ profileId, profileVersion, requirementId: id,
      source: { ...source, locator: rule.locator }, path, expected, observed, state,
      severity: state === 'violation' ? 'error' : ['partial', 'unsupported', 'ambiguous'].includes(state) ? 'warning' : 'information',
      reason, lossAction: state === 'violation' ? 'preserve-source-and-report' : 'preserve-source' });
  };
  /** @returns {ConformanceResult} */
  const finish = () => {
    /** @type {Record<ConformanceState, number>} */
    const counts = { conformant: 0, partial: 0, unsupported: 0, ambiguous: 0, inapplicable: 0, violation: 0, 'not-assessed': 0 };
    for (const result of results) counts[result.state] += 1;
    return { profileId, profileVersion, structuralValid: validation.valid,
      status: counts.violation ? 'violation' : counts.partial + counts.unsupported + counts.ambiguous + counts['not-assessed'] ? 'partial' : 'conformant',
      results, counts, validationDiagnostics: validation.diagnostics,
      notAssessed: ['rendered geometry and presentation', 'clinical truth', 'complete NSGC nomenclature'] };
  };
  add('NP-STRUCTURE', '', validation.valid ? 'conformant' : 'violation', 'valid versioned canonical document with admitted operation',
    validation.valid ? 'accepted' : 'rejected', 'Structural validity and admission are distinct from notation conformity and source truth.');
  if (!validation.valid) return finish();
  // The exact canonical validator above, including runtime admission, establishes this model.
  const document = /** @type {import('../index.d.ts').PedigreeDocument} */ (input);
  if (options.probandConditionId !== undefined && !(document.conditions ?? []).some(item => item.id === options.probandConditionId)) throw new TypeError('probandConditionId must identify a declared condition');
  if (profileId === 'source-preserving-canonical-v1') return finish();

  for (const [index, person] of document.persons.entries()) {
    const path = `/persons/${index}`;
    const gender = suppliedState(person.gender);
    const expectedSymbol = person.gender?.status === 'reported' ? identitySymbols.get(normal(person.gender.value)) : undefined;
    if (['spontaneous-loss', 'termination', 'ectopic'].includes(person.reproductiveOutcome?.status ?? '')) {
      add('NP-GENDER', `${path}/displaySymbol`, 'inapplicable', 'outcome-specific glyph', person.displaySymbol, 'An outcome-specific glyph is not an ordinary gender symbol.');
    } else if (person.gender?.status === 'reported' && expectedSymbol === undefined) {
      add('NP-GENDER', `${path}/displaySymbol`, 'not-assessed', 'a supplied identity term within this bounded profile', person.displaySymbol, 'Free-text identity is preserved; unsupported translations are not inferred.');
    } else {
      const state = expectedSymbol ? person.displaySymbol === expectedSymbol ? 'conformant' : 'conformant' : person.displaySymbol === 'diamond' ? 'conformant' : 'ambiguous';
      add('NP-GENDER', `${path}/displaySymbol`, state, expectedSymbol ?? 'diamond or a separately supplied identity basis', person.displaySymbol,
        `Supplied gender state: ${gender}; assigned sex is not used to infer identity.`);
    }
    const assigned = suppliedState(person.sexAssignedAtBirth);
    const assignedState = person.sexAssignedAtBirth?.status === 'reported'
      ? assignedSexTerms.has(normal(person.sexAssignedAtBirth.value)) ? 'conformant' : 'not-assessed'
      : expectedSymbol === 'diamond' ? 'partial' : 'inapplicable';
    add('NP-ASSIGNED-SEX', `${path}/sexAssignedAtBirth`, assignedState, 'separate supplied assigned-sex observation when available', assigned,
      'No value is invented, and an unknown observation is not equivalent to an omitted observation.');

    const selections = (document.shadingConditions ?? []).map(id => ({ id, finding: (person.findings ?? []).find(item => item.conditionId === id) }));
    if (document.shadingFinding) selections.push({ id: document.shadingFinding, finding: (person.findings ?? []).find(item => item.label === document.shadingFinding) });
    for (const selection of selections) add('NP-FINDING', `${path}/findings`, 'conformant', 'condition-specific observation; no globally-unaffected inference',
      selection.finding?.status ?? 'not-recorded', `The condition-specific selection ${selection.id} preserves its supplied missingness and status.`);
    for (const [findingIndex, finding] of (person.findings ?? []).entries()) if (finding.carrierStatus !== undefined || finding.clinicalStatus !== undefined) {
      add('NP-CARRIER', `${path}/findings/${findingIndex}`, 'conformant', 'independent carrier and manifestation observations',
        { carrierStatus: finding.carrierStatus ?? 'not-recorded', clinicalStatus: finding.clinicalStatus ?? 'not-recorded' },
        'A source assertion does not certify the rendered pattern; the historical central dot is not the current convention.');
    }
    if (person.reproductiveOutcome) add('NP-OUTCOME', `${path}/reproductiveOutcome`, 'not-assessed', outcomes[person.reproductiveOutcome.status], person.reproductiveOutcome.status,
      'This is the corrected rendering expectation, not evidence that a glyph was inspected.');
  }

  const proband = document.persons.find(person => person.id === document.probandId);
  const probandFinding = proband?.findings?.find(finding => finding.conditionId === options.probandConditionId);
  const probandState = !proband ? 'inapplicable' : options.probandConditionId === undefined ? 'not-assessed'
    : probandFinding?.status === 'present' ? 'conformant' : probandFinding?.status === 'absent' ? 'violation' : 'ambiguous';
  add('NP-PROBAND', '/probandId', probandState, 'affected premise for explicitly identified proband condition',
    proband ? options.probandConditionId === undefined ? 'focus not supplied' : probandFinding?.status ?? 'not-recorded' : 'not supplied',
    'A selected shading condition alone does not establish the reason for the proband role; no other condition is inferred.');
  add('NP-CONSULTAND', '/consultandId', document.consultandId ? 'conformant' : 'inapplicable', 'independently supplied consultand identity',
    document.consultandId ?? 'not supplied', 'Consultand and proband may coincide; consultand does not assert affectedness.');

  let gestationCount = 0; let donorCount = 0; let extensionCount = 0;
  for (const [index, relation] of document.parentages.entries()) {
    const path = `/parentages/${index}`;
    if (relation.kind === 'gestational') {
      gestationCount += 1;
      const asserted = relation.certainty === 'reported' && !relation.hypothesisId;
      const knownRole = ['carrier', 'genetic-and-gestational'].includes(relation.gestationalRole ?? '');
      add('NP-GESTATION', path, asserted && knownRole ? 'conformant' : 'ambiguous', relation.gestationalRole === 'genetic-and-gestational' ? 'no non-genetic G assertion' : 'G only for explicit reported non-genetic carrier',
        relation.gestationalRole ?? 'not-recorded', 'Absence of a genetic edge is not evidence of non-genetic carriage; separate typed genetic assertions are retained.');
    }
    if (relation.kind === 'genetic' && relation.donor === true) {
      donorCount += 1;
      add('NP-DONOR', path, relation.certainty === 'reported' && !relation.hypothesisId ? 'conformant' : 'ambiguous', 'D only for explicit reported genetic donor',
        { donor: true, certainty: relation.certainty }, 'Intended parenthood and a reproductive event do not create donor or genetic assertions.');
    }
    if (['foster', 'social'].includes(relation.kind) || relation.hypothesisId) {
      extensionCount += 1;
      add('NP-EXTENSION', path, 'unsupported', 'construct defined in the selected NSGC source subset', relation.hypothesisId ? 'alternative parentage hypothesis' : relation.kind,
        'This canonical project extension is retained and labelled, but is outside the selected notation subset.');
    }
  }
  for (const [index, group] of (document.multipleBirths ?? []).entries()) if (['mixed', 'polyzygotic'].includes(group.zygosity)) {
    extensionCount += 1;
    add('NP-EXTENSION', `/multipleBirths/${index}`, 'unsupported', 'source-defined zygosity notation', group.zygosity, 'Structured project extensions are not reclassified as source-defined symbols.');
  }
  for (const [index, union] of document.unions.entries()) if (union.episodes?.length) {
    extensionCount += 1;
    add('NP-EXTENSION', `/unions/${index}/episodes`, 'unsupported', 'source-defined relationship notation', 'temporal episodes', 'Temporal source history is retained; this profile does not certify its drawing notation.');
  }
  if (!gestationCount) add('NP-GESTATION', '/parentages', 'inapplicable', 'explicit gestational relation', 'not supplied', 'No carrier status is inferred.');
  if (!donorCount) add('NP-DONOR', '/parentages', 'inapplicable', 'explicit donor assertion', 'not supplied', 'No donor status is inferred.');
  if (!extensionCount) add('NP-EXTENSION', '', 'inapplicable', 'labelled project extension', 'not supplied', 'No extension was present in the assessed source.');
  add('NP-GEOMETRY', '', 'not-assessed', 'separate source-bound rendered geometry and presentation evidence', 'not inspected',
    'Model diagnostics do not certify rendered symbols, layout, accessibility, source truth or full nomenclature conformance.');
  return finish();
}
