// @ts-check
import { validatePedigree } from './pedigree.mjs';
import contract from '../qualification/standards-interchange/notation-contract.json' with { type: 'json' };

/** @typedef {import('../index.d.ts').PedigreeDocument} Document */
/** @typedef {import('../index.d.ts').PedigreeAdmissionPolicy} Admission */
/** @typedef {'conformant'|'partial'|'unsupported'|'ambiguous'|'inapplicable'|'violation'|'not-assessed'} State */
/** @typedef {{profileId:string, profileRevision:number, requirementId:string, ruleId:string, sourceId:string, sourceEdition:string, sourceUrl:string, sourceLocator:string, path:string, state:State, expected:unknown, observed:unknown, severity:'info'|'warning'|'error', reason:string, lossAction:'preserve-source'}} ProfileDiagnostic */
/** @typedef {{profile?:string, revision?:number, probandConditionId?:string, requestedCapabilities?:string[], admission?:Admission}} Options */

export const PEDIGREE_NOTATION_PROFILE = Object.freeze({ id: contract.id, revision: contract.revision });
export class PedigreeConformanceError extends Error {
  /** @param {string} message @param {readonly unknown[]} [diagnostics] */
  constructor(message, diagnostics = []) {
    super(message); this.name = 'PedigreeConformanceError'; this.diagnostics = diagnostics;
  }
}
/** Independent copies prevent report edits from mutating source. @param {unknown} value */
function copy(value) { return value === undefined ? null : structuredClone(value); }

/**
 * Assess assertions, not geometry or clinical truth. Export admission applies
 * because diagnostics disclose source values; no new permission is introduced.
 * @param {Document} document @param {Options} [options]
 */
export function assessPedigreeConformance(document, options = {}) {
  if (!options || typeof options !== 'object' || Array.isArray(options)
      || Object.keys(options).some(key => !['profile', 'revision', 'probandConditionId', 'requestedCapabilities', 'admission'].includes(key))) {
    throw new PedigreeConformanceError('Unsupported conformance options');
  }
  const checked = validatePedigree(document, { ...(options.admission === undefined ? {} : { admission: options.admission }), operation: 'export' });
  if (!checked.valid) throw new PedigreeConformanceError('Canonical validity/admission must pass before notation assessment', checked.diagnostics);
  if (options.probandConditionId !== undefined && !(document.conditions ?? []).some(c => c.id === options.probandConditionId)) {
    throw new PedigreeConformanceError('probandConditionId must name a supplied condition');
  }
  if (options.requestedCapabilities !== undefined && (!Array.isArray(options.requestedCapabilities)
      || options.requestedCapabilities.length > 32 || options.requestedCapabilities.some(item => typeof item !== 'string' || !item.length || item.length > 128))) {
    throw new PedigreeConformanceError('requestedCapabilities must be at most 32 bounded names');
  }
  const profileId = options.profile ?? contract.id;
  const profileRevision = options.revision ?? contract.revision;
  if (typeof profileId !== 'string' || !profileId.length || profileId.length > 128 || !Number.isSafeInteger(profileRevision) || profileRevision < 1) {
    throw new PedigreeConformanceError('A bounded profile ID and positive integer revision are required');
  }
  /** @type {ProfileDiagnostic[]} */
  const diagnostics = [];
  /** @param {string} ruleId @param {string} path @param {State} state @param {unknown} expected @param {unknown} observed @param {string} reason */
  function emit(ruleId, path, state, expected, observed, reason) {
    const rule = contract.rules.find(item => item.id === ruleId);
    if (!rule) throw new PedigreeConformanceError('Unbound notation rule');
    const source = Object.entries(contract.sources).find(([id]) => id === rule.source)?.[1];
    if (!source) throw new PedigreeConformanceError('Unbound notation source');
    diagnostics.push({ profileId, profileRevision, requirementId: rule.requirement, ruleId,
      sourceId: rule.source, sourceEdition: source.edition, sourceUrl: source.url, sourceLocator: rule.locator,
      path, state, expected: copy(expected), observed: copy(observed),
      severity: state === 'violation' ? 'error' : ['ambiguous', 'partial', 'unsupported'].includes(state) ? 'warning' : 'info',
      reason, lossAction: 'preserve-source' });
  }
  if (profileId !== contract.id || profileRevision !== contract.revision) {
    emit('N13', '', 'unsupported', PEDIGREE_NOTATION_PROFILE, { profileId, profileRevision }, 'Requested diagnostic profile revision is not implemented; the source notationProfile is unchanged.');
  } else {
    for (const [index, person] of document.persons.entries()) {
      const path = `/persons/${index}`;
      const gender = person.gender;
      const value = gender?.status === 'reported' ? gender.value?.trim().toLowerCase() : undefined;
      // Narrow literal vocabulary; no sex-to-gender or symbol-to-identity inference.
      const expected = value && ['man', 'boy', 'trans man'].includes(value) ? 'square'
        : value && ['woman', 'girl', 'trans woman'].includes(value) ? 'circle'
          : gender?.status === 'unknown' || (value && ['nonbinary', 'non-binary', 'gender-diverse', 'gender diverse'].includes(value)) ? 'diamond' : null;
      const outcomeGlyph = ['spontaneous-loss', 'termination', 'ectopic'].includes(person.reproductiveOutcome?.status ?? '');
      emit('N01', `${path}/displaySymbol`, outcomeGlyph ? 'inapplicable' : expected === null ? 'ambiguous' : person.displaySymbol === expected ? 'conformant' : 'violation',
        outcomeGlyph ? 'Outcome-specific glyph' : expected ?? 'Explicitly understood gender; otherwise preserve uncertainty', { displaySymbol: person.displaySymbol, gender: gender ?? null },
        outcomeGlyph ? 'An outcome-specific glyph is not an ordinary gender symbol.' : expected === null ? 'No category is inferred from absent or unrecognised literal gender.' : 'Compare supplied assertions without replacing either field.');
      emit('N02', path, 'conformant', 'Separate observations; no alignment inference',
        { gender: gender ?? null, sexAssignedAtBirth: person.sexAssignedAtBirth ?? null, displaySymbol: person.displaySymbol },
        'Independent fields and omissions are preserved; their truth is not verified.');
      const selected = document.shadingConditions ?? [];
      if (!selected.length && !document.shadingFinding) emit('N05', `${path}/findings`, 'inapplicable', 'Selected-condition display', null, 'No finding selected.');
      for (const conditionId of selected.length ? selected : document.shadingFinding ? [document.shadingFinding] : []) {
        const finding = (person.findings ?? []).find(f => selected.length ? f.conditionId === conditionId : f.label === conditionId);
        emit('N05', `${path}/findings`, finding?.status === 'present' || finding?.status === 'absent' ? 'conformant' : 'ambiguous',
          'Condition-specific presence/absence/unknown/uncertain/unrecorded', { conditionId, status: finding?.status ?? 'unrecorded' }, 'No global affectedness assertion.');
      }
      const carriers = (person.findings ?? []).filter(f => f.carrierStatus !== undefined || f.clinicalStatus !== undefined);
      emit('N06', `${path}/findings`, carriers.length ? 'partial' : 'inapplicable', 'Condition-specific states and distinguishable legend; no historical carrier dot', carriers,
        carriers.length ? 'Source states retained; rendered patterns/legend need separate assessment.' : 'No carrier/clinical-status assertion.');
      if (person.adoption) emit('N11', `${path}/adoption`, person.adoption.status === 'unknown' ? 'ambiguous' : 'partial', 'Separate adoption/genetic meaning and placement', person.adoption, 'Placement/line geometry not assessed.');
      if (person.reproductiveOutcome) emit('N12', `${path}/reproductiveOutcome`, person.reproductiveOutcome.status === 'unknown' ? 'ambiguous' : 'partial',
        'Outcome-specific slashes; ectopic ECT and slash; spontaneous loss unchanged by generic deceased marking',
        { outcome: person.reproductiveOutcome, lifeStatus: person.lifeStatus ?? null }, 'Source outcome retained; geometry not assessed.');
    }
    const proband = document.persons.find(p => p.id === document.probandId);
    const finding = proband?.findings?.find(f => f.conditionId === options.probandConditionId && options.probandConditionId !== undefined);
    emit('N03', '/probandId', !proband ? 'inapplicable' : finding?.status === 'present' ? 'conformant' : finding?.status === 'absent' ? 'violation' : 'ambiguous',
      'Affected proband for an explicitly selected condition',
      { personId: document.probandId ?? null, conditionId: options.probandConditionId ?? null, status: finding?.status ?? 'unrecorded' },
      'The named condition scopes the check; no finding is created and no role removed.');
    emit('N04', '/consultandId', document.consultandId ? 'conformant' : 'inapplicable', 'Consultand need not be affected', document.consultandId,
      'This role neither creates affectedness nor excludes an affected individual.');
    for (const [index, relation] of document.parentages.entries()) {
      const path = `/parentages/${index}`;
      emit('N09', path, ['social', 'foster'].includes(relation.kind) ? 'unsupported'
        : relation.hypothesisId || relation.certainty !== 'reported' ? 'partial' : 'conformant',
        'Typed assertions, provenance and uncertainty; no inferred genetic/partnership edge', relation,
        ['social', 'foster'].includes(relation.kind) ? 'Retained project extension, not full NSGC notation conformance.' : 'Preservation does not establish biological truth or legal-parent equivalence.');
      const uncertain = relation.certainty !== 'reported' || Boolean(relation.hypothesisId);
      if (relation.kind === 'gestational') emit('N07', path,
        uncertain || !relation.gestationalRole || relation.gestationalRole === 'unknown' ? 'ambiguous' : relation.gestationalRole === 'carrier' ? 'conformant' : 'inapplicable',
        'G only for explicit reported carrier status; not for dual contribution',
        { gestationalRole: relation.gestationalRole ?? 'unrecorded', certainty: relation.certainty, hypothesisId: relation.hypothesisId ?? null,
          markerEligible: uncertain || !relation.gestationalRole || relation.gestationalRole === 'unknown' ? null : relation.gestationalRole === 'carrier' },
        'Absence of a genetic edge does not establish non-genetic carriage.');
      if (relation.kind === 'genetic') emit('N08', path, uncertain || relation.donor === undefined ? 'ambiguous' : 'conformant', 'D only for explicit reported donor=true',
        { donor: relation.donor ?? 'unrecorded', contribution: relation.contribution ?? 'unrecorded', certainty: relation.certainty,
          hypothesisId: relation.hypothesisId ?? null, markerEligible: uncertain || relation.donor === undefined ? null : relation.donor }, 'No donation inferred from intended parenthood, union or event.');
      if (relation.kind === 'adoptive') emit('N11', path, relation.certainty !== 'reported' || relation.hypothesisId ? 'ambiguous' : 'partial',
        'Adoption certainty and hypothesis retained; placement assessed separately', relation, 'Adoption does not imply genetic parentage.');
    }
    for (const [index, group] of (document.multipleBirths ?? []).entries()) emit('N10', `/multipleBirths/${index}`,
      group.zygosity === 'unknown' ? 'ambiguous' : 'partial', 'Explicit zygosity and exact MZ membership; no DZ default', group,
      'Corrected not-monozygotic wording is not proof of dizygosity; connector geometry assessed separately.');
    for (const ruleId of ['N07', 'N08', 'N09', 'N10', 'N11', 'N12']) if (!diagnostics.some(d => d.ruleId === ruleId)) {
      emit(ruleId, '', 'inapplicable', 'Corresponding source assertion is supplied', null, 'No applicable assertion in this source.');
    }
    for (const capability of options.requestedCapabilities ?? []) if (!['source-assertions', 'rendered-geometry', 'clinical-truth'].includes(capability)) {
      emit('N13', '', 'unsupported', 'Bounded source-assertions profile only', capability, 'Outside this profile; source remains unchanged.');
    }
    emit('N13', '', 'not-assessed', 'Independent rendered glyph, line, layout and legend checks', null, 'Canonical input cannot certify geometry.');
    emit('N14', '', 'not-assessed', 'Separate clinical/record authority', null, 'Clinical truth is not assessed.');
  }
  /** @type {State[]} */
  const precedence = ['violation', 'unsupported', 'ambiguous', 'partial', 'not-assessed', 'conformant', 'inapplicable'];
  const state = precedence.find(item => diagnostics.some(d => d.state === item)) ?? 'not-assessed';
  return { profileId, profileRevision, sourceDocumentId: document.id, sourceSchemaVersion: document.schemaVersion,
    structuralValidity: 'valid', state, diagnostics,
    counts: Object.fromEntries(contract.states.map(item => [item, diagnostics.filter(d => d.state === item).length])),
    clinicalTruth: 'not-assessed', renderedGeometry: 'not-assessed', sourceModified: false };
}
