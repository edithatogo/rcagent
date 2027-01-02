// @ts-check
import { validatePedigree } from './pedigree.mjs';

/** @typedef {import('../index.d.ts').PedigreeDocument} Document */
/** @typedef {import('../index.d.ts').PedigreeParentage} Parentage */
/** @typedef {import('../index.d.ts').PedigreeAdmissionPolicy} Admission */
/** @typedef {{inheritance:'diploid-autosomal', founderAssumption:'unrelated-noninbred', hypothesisId?:string, admission?:Admission}} AnalysisOptions */
/** @typedef {AnalysisOptions & {sexByPerson:Record<string,'male'|'female'|'unknown'>, parentSlots?:Record<string,{paternal:string,maternal:string}>}} EngineOptions */

export const PEDIGREE_ANALYSIS_PROFILE = Object.freeze({ id: 'explicit-diploid-autosomal-v1', revision: 1 });
export class PedigreeAnalysisError extends Error {
  /** @param {string} code @param {string} path @param {string} message */
  constructor(code, path, message) { super(message); this.name = 'PedigreeAnalysisError'; this.diagnostics = [{ code, path, message }]; }
}
/** @param {string} code @param {string} path @param {string} message @returns {never} */
function fail(code, path, message) { throw new PedigreeAnalysisError(code, path, message); }

/**
 * A thin projection, not a kinship algorithm. Only selected explicit genetic
 * assertions enter the autosomal DAG; supplied facts remain in the sidecar.
 * @param {Document} document @param {AnalysisOptions} options
 */
export function projectPedigreeForKinship2(document, options) {
  const validation = validatePedigree(document, { ...(options?.admission === undefined ? {} : { admission: options.admission }), operation: 'export' });
  if (!validation.valid) fail('INVALID_CANONICAL_SOURCE', '', JSON.stringify(validation.diagnostics));
  if (!options || options.inheritance !== 'diploid-autosomal' || options.founderAssumption !== 'unrelated-noninbred') {
    fail('UNDECLARED_ANALYTICAL_ASSUMPTIONS', '', 'Explicit diploid-autosomal and unrelated-noninbred founder assumptions are required; they are not observed facts.');
  }
  if (Object.keys(options).some(k => !['inheritance', 'founderAssumption', 'hypothesisId', 'admission'].includes(k))) fail('UNSUPPORTED_ANALYSIS_OPTION', '', 'Unknown analytical option');
  if ((document.parentageHypotheses ?? []).length && !options.hypothesisId) fail('UNRESOLVED_HYPOTHESES', '/parentageHypotheses', 'Select one explicit scenario before projection.');
  if (Object.hasOwn(options, 'hypothesisId') && (typeof options.hypothesisId !== 'string' || !options.hypothesisId || !(document.parentageHypotheses ?? []).some(h => h.id === options.hypothesisId))) fail('UNKNOWN_HYPOTHESIS', '/parentageHypotheses', 'A supplied scenario must be a nonempty declared hypothesis ID.');
  for (const [i, person] of document.persons.entries()) if (person.groupCount) fail('AGGREGATE_NOT_INDIVIDUAL', `/persons/${i}/groupCount`, 'An aggregate glyph cannot be an analytical individual.');
  /** @type {{path:string,reason:string,assertion:Parentage}[]} */
  const excluded = [];
  /** @type {Parentage[]} */
  const edges = [];
  for (const [index, relation] of document.parentages.entries()) {
    const path = `/parentages/${index}`;
    const reason = relation.hypothesisId && relation.hypothesisId !== options.hypothesisId ? 'unselected-hypothesis'
      : relation.kind !== 'genetic' ? 'non-genetic-assertion'
        : relation.contribution === 'mitochondrial' ? 'non-autosomal-contribution' : null;
    if (reason) { excluded.push({ path, reason, assertion: structuredClone(relation) }); continue; }
    if (relation.contribution === 'embryo') fail('UNSUPPORTED_GENETIC_CONTRIBUTION', path, 'Embryo donation does not identify two nuclear genetic contributors in this profile.');
    if (relation.parentId === null) fail('UNKNOWN_GENETIC_PARENT', path, 'Do not invent a founder for an explicit unknown-parent assertion.');
    if (relation.certainty !== 'reported' && !(relation.hypothesisId && relation.hypothesisId === options.hypothesisId)) fail('UNRESOLVED_GENETIC_ASSERTION', path, 'Uncertain base parentage requires an explicitly modelled scenario.');
    edges.push(structuredClone(relation));
  }
  const parents = new Map(document.persons.map(p => [p.id, edges.filter(e => e.childId === p.id).map(e => e.parentId)]));
  for (const [id, ids] of parents) if (ids.length !== 0 && ids.length !== 2) fail('INCOMPLETE_DIPLOID_PARENTAGE', '/parentages', `Person ${id} must have exactly two represented nuclear parents or be a declared-model founder; no missing parent is invented.`);
  /** @type {string[]} */
  const ids = [];
  const remaining = new Set(document.persons.map(p => p.id));
  while (remaining.size) {
    const ready = [...remaining].filter(id => (parents.get(id) ?? []).every(p => p !== null && ids.includes(p))).sort();
    if (!ready.length) fail('DIRECTED_GENETIC_CYCLE', '/parentages', 'Selected genetic assertions must form a directed acyclic graph.');
    for (const id of ready) { ids.push(id); remaining.delete(id); }
  }
  // A selected DAG cannot erase separately supplied relatedness assertions.
  /** @type {Map<string, Set<string>>} */
  const ancestors = new Map();
  for (const id of ids) {
    const inherited = new Set([id]);
    for (const parent of parents.get(id) ?? []) if (parent !== null) {
      for (const ancestor of ancestors.get(parent) ?? []) inherited.add(ancestor);
    }
    ancestors.set(id, inherited);
  }
  for (const [index, union] of document.unions.entries()) if (union.consanguinity?.status === 'present') {
    const [first, second] = union.memberIds;
    const firstAncestors = ancestors.get(first); const secondAncestors = ancestors.get(second);
    if (!firstAncestors || !secondAncestors || ![...firstAncestors].some(id => secondAncestors.has(id))) {
      fail('UNRESOLVED_CONSANGUINITY', `/unions/${index}/consanguinity`, 'Supplied consanguinity needs explicit connecting ancestry in the selected scenario; unrelated founders cannot erase it.');
    }
  }
  /** @type {string[][]} */
  const monozygoticGroups = [];
  for (const [i, group] of (document.multipleBirths ?? []).entries()) {
    if (group.zygosity === 'unknown') fail('UNKNOWN_ZYGOSITY', `/multipleBirths/${i}`, 'Unknown zygosity cannot silently become independent meioses.');
    const groups = group.zygosity === 'monozygotic' ? [group.memberIds] : group.zygosity === 'mixed' ? group.monozygoticSubgroups ?? [] : [];
    for (const members of groups) {
      const first = members[0];
      if (!first || members.some(id => JSON.stringify([...(parents.get(id) ?? [])].sort()) !== JSON.stringify([...(parents.get(first) ?? [])].sort()))) fail('MZ_PARENTAGE_MISMATCH', `/multipleBirths/${i}`, 'MZ members need identical explicitly selected genetic parents.');
      if (!(parents.get(first) ?? []).length) fail('MZ_FOUNDER_ASSUMPTION_CONFLICT', `/multipleBirths/${i}`, 'MZ sharing cannot coexist with unrelated founders in this profile; explicit genetic parents are required.');
      monozygoticGroups.push([...members]);
    }
  }
  return { profile: PEDIGREE_ANALYSIS_PROFILE.id, revision: 1, sourceDocumentId: document.id, ids, edges,
    founders: ids.filter(id => !(parents.get(id) ?? []).length), monozygoticGroups,
    selectedHypothesis: options.hypothesisId ?? null, excludedAssertions: excluded,
    assumptions: { inheritance: options.inheritance, founderAssumption: options.founderAssumption, missingParentPolicy: 'abstain', genotypeEstimated: false },
    canonicalSource: structuredClone(document),
    limits: 'Expected inheritance under supplied assumptions. No inferred social, legal, gestational, sex, phenotype or genotype assertion.' };
}

/** @param {Document} document @param {EngineOptions} options */
export function createKinship2Request(document, options) {
  const { sexByPerson, parentSlots = {}, ...analysisOptions } = options ?? {};
  const projection = projectPedigreeForKinship2(document, analysisOptions);
  if (!sexByPerson || typeof sexByPerson !== 'object' || Array.isArray(sexByPerson)
      || !parentSlots || typeof parentSlots !== 'object' || Array.isArray(parentSlots)) fail('EXPLICIT_ENGINE_MAPPING_REQUIRED', '', 'Supply explicit external sex and parent-slot mappings; do not infer them from glyphs.');
  for (const mapping of [sexByPerson, parentSlots]) if (Object.keys(mapping).some(id => !projection.ids.includes(id))) fail('UNKNOWN_ENGINE_ID', '', 'Engine mapping references an undeclared person.');
  /** @type {{id:string, father:string|null, mother:string|null, sex:number}[]} */
  const rows = [];
  for (const id of projection.ids) {
    const sex = Object.hasOwn(sexByPerson, id) ? sexByPerson[id] : undefined;
    if (!sex || !['male', 'female', 'unknown'].includes(sex)) fail('EXPLICIT_ENGINE_MAPPING_REQUIRED', '', `Explicit external sex required for ${id}.`);
    const relations = projection.edges.filter(e => e.childId === id);
    const mapping = Object.hasOwn(parentSlots, id) ? parentSlots[id] : undefined;
    if (Object.hasOwn(parentSlots, id) && (!mapping || typeof mapping !== 'object' || Array.isArray(mapping)
      || Object.keys(mapping).length !== 2 || typeof mapping.paternal !== 'string' || !mapping.paternal || typeof mapping.maternal !== 'string' || !mapping.maternal)) fail('INVALID_ENGINE_PARENT_SLOTS', '', 'A supplied engine mapping must contain exactly two nonempty paternal/maternal IDs; explicit null is not absence.');
    const father = mapping ? mapping.paternal : relations.find(e => e.role === 'paternal')?.parentId ?? null;
    const mother = mapping ? mapping.maternal : relations.find(e => e.role === 'maternal')?.parentId ?? null;
    if (relations.length && (!father || !mother || father === mother || !relations.some(e => e.parentId === father) || !relations.some(e => e.parentId === mother))) fail('EXPLICIT_ENGINE_MAPPING_REQUIRED', '/parentages', 'Map both analytical slots to existing genetic assertions.');
    if (!relations.length && (father || mother)) fail('INVENTED_ENGINE_PARENT', '/parentages', 'A founder cannot acquire a mapped parent absent from selected source assertions.');
    for (const [role, parent] of [['paternal', father], ['maternal', mother]]) if (relations.some(e => e.parentId === parent && e.role && e.role !== 'unspecified' && e.role !== role)) fail('CONFLICTING_ENGINE_PARENT_ROLE', '/parentages', 'Engine mapping contradicts an explicit source role.');
    if (father && sexByPerson[father] !== 'male' || mother && sexByPerson[mother] !== 'female') fail('KINSHIP2_UNSUPPORTED_SEX_MAPPING', '/parentages', 'kinship2 requires male father/female mother slots; preserve incompatible source and abstain.');
    rows.push({ id, father, mother, sex: sex === 'male' ? 1 : sex === 'female' ? 2 : 3 });
  }
  if (rows.every(row => row.sex === 3)) fail('KINSHIP2_ALL_UNKNOWN_SEX', '', 'kinship2 pedigree constructor does not admit an all-unknown sex vector.');
  for (const group of projection.monozygoticGroups) if (new Set(group.map(id => sexByPerson[id])).size > 1) fail('KINSHIP2_MZ_SEX_MISMATCH', '/multipleBirths', 'The engine requires compatible MZ sex mappings; source is not rewritten.');
  const relation = projection.monozygoticGroups.flatMap(group => group.slice(1).map(id => ({ id1: group[0], id2: id, code: 1 })));
  const mappings = { sexByPerson: structuredClone(sexByPerson), parentSlots: structuredClone(parentSlots) };
  const requestIdentity = JSON.stringify({ schemaVersion: 'pedigree-analysis-request/1', profile: projection.profile, revision: projection.revision,
    sourceDocumentId: projection.sourceDocumentId, ids: projection.ids, edges: projection.edges, founders: projection.founders,
    selectedHypothesis: projection.selectedHypothesis, assumptions: projection.assumptions, rows, relation, mappings });
  return { ...projection, engine: 'kinship2', engineInterface: 'pedigree-object', requestIdentity, rows, relation, mappings,
    engineBoundary: 'External process selected by the host. Request creates no inferred source sex or parental roles.' };
}

/** @typedef {{requestIdentity:string, ids:string[], kinship:number[][], engine:{name:string,version:string,source:string}}} EngineResult */
/** Validate result identity/conventions, not its independent numerical correctness. @param {Document} document @param {EngineOptions} options @param {EngineResult} result */
export function acceptKinship2Result(document, options, result) {
  const request = createKinship2Request(document, options);
  if (!result || typeof result.requestIdentity !== 'string' || result.requestIdentity !== request.requestIdentity) fail('ENGINE_REQUEST_MISMATCH', '/requestIdentity', 'Engine envelope must echo the exact request identity; this consistency binding is not authentication or numerical proof.');
  const ids = request.ids; const n = ids.length; const tolerance = 1e-12;
  if (!result || !Array.isArray(result.ids) || result.ids.length !== n || new Set(result.ids).size !== n || ids.some(id => !result.ids.includes(id))) fail('ENGINE_ID_MISMATCH', '/ids', 'Returned rows must identify exactly the requested individuals.');
  if (!result.engine || result.engine.name !== 'kinship2' || typeof result.engine.version !== 'string' || !result.engine.version || typeof result.engine.source !== 'string' || !result.engine.source) fail('ENGINE_PROVENANCE_REQUIRED', '/engine', 'Retain caller-supplied engine version/source; this is not independent attestation.');
  if (!Array.isArray(result.kinship) || result.kinship.length !== n || result.kinship.some(row => !Array.isArray(row) || row.length !== n || row.some(v => typeof v !== 'number' || !Number.isFinite(v) || v < -tolerance || v > 1 + tolerance))) fail('INVALID_KINSHIP_MATRIX', '/kinship', 'Expected finite square kinship values in [0,1].');
  const matrix = ids.map(id => ids.map(other => {
    const row = result.kinship[result.ids.indexOf(id)]; const value = row?.[result.ids.indexOf(other)];
    if (value === undefined) return fail('INVALID_KINSHIP_MATRIX', '/kinship', 'Missing matrix cell');
    return value;
  }));
  for (const [i, row] of matrix.entries()) for (const [j, value] of row.entries()) {
    const transpose = matrix[j]?.[i];
    if (transpose === undefined || Math.abs(value - transpose) > tolerance || i === j && value < 0.5 - tolerance) fail('INVALID_KINSHIP_CONVENTION', '/kinship', 'Kinship must be symmetric with nonnegative inbreeding under this profile.');
  }
  return { request, ids, kinship: matrix, additiveRelationship: matrix.map(row => row.map(v => 2 * v)),
    inbreeding: matrix.map((row, i) => 2 * (row[i] ?? NaN) - 1), engine: structuredClone(result.engine),
    validation: 'request-identity-shape-conventions-only', independentNumericalQualification: 'requires-source-bound-execution-receipt' };
}

/** @param {'kinship-matrix'|'genotype-matrix'|'image'} input */
export function pedigreeInverseLimit(input) {
  if (!['kinship-matrix', 'genotype-matrix', 'image'].includes(input)) fail('UNSUPPORTED_INVERSE_INPUT', '', 'Select a declared inverse limitation.');
  return { state: 'unsupported', code: 'NON_IDENTIFIABLE_INVERSE', input,
    reason: 'A matrix or image does not uniquely identify original assertions, ancestry direction, omitted people, gestation, adoption, identity or provenance.',
    alternative: 'Use retained canonical source plus checked mappings; reconstruction from a reduced artifact alone is not implemented.' };
}
