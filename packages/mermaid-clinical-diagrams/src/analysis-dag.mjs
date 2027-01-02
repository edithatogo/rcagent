import { validatePedigree } from './pedigree.mjs';
import { canonicalFieldPaths, exportPedigree, PedigreeInterchangeError } from './interchange.mjs';

/** @typedef {import('../index.d.ts').PedigreeAnalysisResult} AnalysisResult */
/** @type {import('../index.d.ts').PedigreeAnalysisAssumptions} */
const requiredAssumptions = { inheritance: 'diploid-autosomal', founders: 'unrelated-noninbred', missingParents: 'unrelated-unobserved' };
/** @param {string} code @param {string} path @param {string} message @returns {never} */
function fail(code, path, message) { throw new PedigreeInterchangeError(message, [{ code, path, message }]); }
/** @param {unknown} value @returns {value is Record<string, unknown>} */
const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value) && [Object.prototype, null].includes(Object.getPrototypeOf(value));

/** Export an explicitly assumed DAG to an external numerical engine; no kinship is calculated here.
 * @param {unknown} input
 * @param {Partial<import('../index.d.ts').PedigreeAnalysisOptions>} [options]
 * @returns {AnalysisResult}
 */
export function projectPedigreeAnalysis(input, options = {}) {
  if (!plain(options)) throw new TypeError('Analytical options must be a plain object');
  for (const key of Object.keys(options)) if (!['assumptions', 'allowLoss', 'parentSlots', 'sexByPerson', 'hypothesisId', 'admission'].includes(key)) throw new TypeError(`Unsupported analytical option ${key}`);
  const validation = validatePedigree(input, { ...(options.admission === undefined ? {} : { admission: options.admission }), operation: 'export' });
  if (!validation.valid) throw new PedigreeInterchangeError('Invalid or unadmitted analytical source', validation.diagnostics);
  // The exact canonical validator above establishes the admitted model.
  const document = /** @type {import('../index.d.ts').PedigreeDocument} */ (input);
  for (const [index, person] of document.persons.entries()) if (person.groupCount !== undefined) {
    fail('UNSUPPORTED_AGGREGATE_IDENTITY', `/persons/${index}/groupCount`, 'An aggregate sibling glyph does not identify one analytical individual; this profile requires separately identified people.');
  }
  const assumptions = options.assumptions;
  if (!plain(assumptions)) fail('ANALYTICAL_ASSUMPTIONS_REQUIRED', '/assumptions', 'Supply explicit inheritance, founder and missing-parent modelling assumptions.');
  if (Object.keys(assumptions).length !== 3 || Object.entries(requiredAssumptions).some(([key, value]) => assumptions[key] !== value)) {
    fail('UNSUPPORTED_ANALYTICAL_ASSUMPTIONS', '/assumptions', 'This profile supports only declared diploid autosomal inheritance with unrelated non-inbred founders and unrelated unobserved parents.');
  }
  if (options.allowLoss !== undefined && typeof options.allowLoss !== 'boolean') throw new TypeError('allowLoss must be boolean');
  if ((document.parentageHypotheses ?? []).length && options.hypothesisId === undefined) fail('HYPOTHESIS_SELECTION_REQUIRED', '/hypothesisId', 'Select one hypothesis explicitly, or null for the base graph.');
  const scenarioId = options.hypothesisId ?? null;
  if (scenarioId !== null && !(document.parentageHypotheses ?? []).some(item => item.id === scenarioId)) fail('UNKNOWN_ANALYTICAL_HYPOTHESIS', '/hypothesisId', 'The chosen hypothesis must identify a supplied source scenario.');

  /** @type {AnalysisResult['excludedAssertions']} */
  const excludedAssertions = [];
  /** @type {AnalysisResult['conditionalAssertions']} */
  const conditionalAssertions = [];
  /** @type {{ edge: import('../index.d.ts').PedigreeParentage; index: number }[]} */
  const active = [];
  for (const [index, edge] of document.parentages.entries()) {
    const path = `/parentages/${index}`;
    let reason;
    if (edge.hypothesisId && edge.hypothesisId !== scenarioId) reason = 'Unselected alternative hypothesis';
    else if (edge.kind !== 'genetic') reason = 'Non-genetic assertion excluded from autosomal inheritance';
    else if (edge.contribution === 'mitochondrial') reason = 'Mitochondrial contribution is outside autosomal inheritance';
    if (reason) {
      excludedAssertions.push({ code: 'ASSERTION_NOT_IN_ANALYTICAL_DAG', path, sourceId: edge.id, reason });
      continue;
    }
    if (edge.contribution === 'embryo') fail('UNSUPPORTED_GENETIC_CONTRIBUTION', `${path}/contribution`, 'An embryo contribution cannot silently become one autosomal parental slot.');
    if (edge.parentId !== null && edge.certainty !== 'reported' && !edge.hypothesisId) fail('UNRESOLVED_GENETIC_PARENTAGE', `${path}/certainty`, 'An uncertain base genetic relationship requires an explicit supported scenario.');
    if (edge.hypothesisId) conditionalAssertions.push({ code: 'CONDITIONAL_GENETIC_ASSERTION', path, sourceId: edge.id, hypothesisId: edge.hypothesisId, certainty: edge.certainty });
    active.push({ edge, index });
  }
  for (const person of document.persons) if (active.filter(item => item.edge.childId === person.id).length > 2) fail('UNSUPPORTED_AUTOSOMAL_ARITY', '/parentages', 'The diploid autosomal profile admits at most two explicit genetic parental slots.');
  for (const { edge, index } of active) if (edge.parentId !== null) {
    const slots = options.parentSlots?.[edge.childId];
    const mapped = slots && (/** @type {const} */ (['paternal', 'maternal'])).some(slot => slots[slot] === edge.parentId);
    if (!['paternal', 'maternal'].includes(edge.role ?? '') && !mapped) fail('PARENT_SLOT_MAPPING_REQUIRED', `/parentages/${index}`, 'Supply an explicit parental role or checked parentSlots mapping; display and identity do not establish it.');
  }

  // Reuse the existing checked parent/sex mapping. This temporary conditional
  // model is never returned as source; original uncertainty remains in retainedSource.
  const projected = structuredClone(document);
  projected.parentages = active.map(({ edge }) => {
    const copy = structuredClone(edge);
    if (copy.hypothesisId) { delete copy.hypothesisId; if (copy.parentId !== null) copy.certainty = 'reported'; }
    return copy;
  });
  delete projected.reproductiveEvents;
  const reduced = exportPedigree(projected, { format: 'phenopackets-v2', allowLoss: true,
    ...(options.parentSlots === undefined ? {} : { parentSlots: options.parentSlots }),
    ...(options.sexByPerson === undefined ? {} : { sexByPerson: options.sexByPerson }),
    ...(options.admission === undefined ? {} : { admission: options.admission }) });
  if (typeof reduced.data === 'string') fail('ANALYTICAL_FORMAT_FAILURE', '/parentages', 'The analytical projection requires structured pedigree rows.');
  /** @type {Map<string, import('../index.d.ts').PedigreeAnalysisRow>} */
  const pending = new Map(reduced.data.persons.map(person => [person.individualId, {
    individualId: person.individualId, paternalId: person.paternalId === '0' ? null : person.paternalId,
    maternalId: person.maternalId === '0' ? null : person.maternalId,
    sex: (/** @type {const} */ ({ MALE: 'male', FEMALE: 'female', UNKNOWN_SEX: 'unknown', OTHER_SEX: 'other' }))[person.sex],
    sourceParentageIds: active.filter(item => item.edge.childId === person.individualId).map(item => item.edge.id).sort(),
  }]));
  for (const { edge, index } of active) if (edge.parentId !== null) {
    const row = pending.get(edge.childId);
    if (!row || ![row.paternalId, row.maternalId].includes(edge.parentId)) fail('PARENT_SLOT_MAPPING_REQUIRED', `/parentages/${index}`, 'The mapping may not silently omit an explicit genetic parent.');
  }
  // ponytail: the canonical 200-person bound keeps this simple repeated DAG scan bounded.
  /** @type {AnalysisResult['rows']} */
  const rows = [];
  /** @type {Map<string, Set<string>>} */
  const ancestors = new Map();
  while (pending.size) {
    const ready = [...pending.values()].filter(row => [row.paternalId, row.maternalId].every(id => id === null || ancestors.has(id))).sort((a, b) => a.individualId.localeCompare(b.individualId, 'en'));
    // Canonical validation has already rejected directed ancestry cycles.
    if (!ready.length) fail('ANALYTICAL_ORDER_FAILURE', '/parentages', 'The supplied graph cannot be topologically ordered.');
    for (const row of ready) {
      const inherited = new Set([row.individualId]);
      for (const parent of [row.paternalId, row.maternalId]) if (parent !== null) {
        const ancestry = ancestors.get(parent);
        if (!ancestry) fail('ANALYTICAL_ORDER_FAILURE', '/parentages', 'The supplied graph cannot be topologically ordered.');
        for (const id of ancestry) inherited.add(id);
      }
      ancestors.set(row.individualId, inherited); rows.push(row); pending.delete(row.individualId);
    }
  }
  for (const [index, union] of document.unions.entries()) if (union.consanguinity?.status === 'present') {
    const [first, second] = union.memberIds;
    const firstAncestors = ancestors.get(first); const secondAncestors = ancestors.get(second);
    if (!firstAncestors || !secondAncestors || ![...firstAncestors].some(id => secondAncestors.has(id))) fail('UNRESOLVED_CONSANGUINITY', `/unions/${index}/consanguinity`, 'Supplied consanguinity needs explicit connecting ancestry or a different founder model; unrelated founders cannot erase it.');
  }

  /** @type {AnalysisResult['monozygoticGroups']} */
  const monozygoticGroups = [];
  for (const [index, group] of (document.multipleBirths ?? []).entries()) {
    if (group.zygosity === 'unknown') fail('UNRESOLVED_ZYGOSITY', `/multipleBirths/${index}/zygosity`, 'Unknown zygosity cannot silently be treated as ordinary siblings.');
    const groups = group.zygosity === 'monozygotic' ? [group.memberIds] : group.monozygoticSubgroups ?? [];
    for (const [subgroupIndex, memberIds] of groups.entries()) {
      const parents = memberIds.map(id => {
        const row = rows.find(item => item.individualId === id);
        if (!row) fail('ANALYTICAL_ORDER_FAILURE', '/multipleBirths', 'A declared birth-group member has no analytical row.');
        return [row.paternalId, row.maternalId];
      });
      if (new Set(parents.map(pair => JSON.stringify(pair))).size !== 1) fail('INCOMPATIBLE_MZ_PARENTAGE', `/multipleBirths/${index}`, 'The bounded numerical profile requires identical mapped parents for monozygotic members.');
      if (parents.some(pair => pair.every(id => id === null))) fail('MZ_FOUNDER_ASSUMPTION_CONFLICT', `/multipleBirths/${index}`, 'MZ sharing cannot coexist with unrelated founders; explicit common genetic parents are required for this subgroup.');
      if (parents.some(pair => pair.includes(null))) fail('INCOMPLETE_MZ_PARENTAGE', `/multipleBirths/${index}`, 'Equal unrepresented parental slots do not establish shared MZ parent identity; both mapped parents must be explicit.');
      monozygoticGroups.push({ id: group.id, memberIds: [...memberIds], sourceRefs: [...group.sourceRefs], ...(group.zygosity === 'mixed' ? { subgroupIndex } : {}) });
    }
  }
  const preserved = new Set(['/schemaVersion', '/id']);
  document.persons.forEach((person, index) => preserved.add(`/persons/${index}/id`));
  for (const { edge, index } of active) {
    for (const key of ['parentId', 'childId', 'kind']) preserved.add(`/parentages/${index}/${key}`);
    if (edge.parentId !== null && ['paternal', 'maternal'].includes(edge.role ?? '')) preserved.add(`/parentages/${index}/role`);
  }
  // Source IDs trace the selected row but do not encode a complete ID-to-edge ledger.
  const losses = canonicalFieldPaths(document).filter(path => !preserved.has(path)).map(path => ({ code: 'FIELD_NOT_REPRESENTED', path, message: 'Autosomal analytical rows do not retain this complete canonical field meaning; preserve retainedSource and this loss report.' }));
  losses.push(...reduced.losses.filter(loss => loss.code === 'UNMAPPED_EXTERNAL_SEX'));
  losses.sort((a, b) => a.path.localeCompare(b.path, 'en') || a.code.localeCompare(b.code, 'en'));
  if (options.allowLoss !== true) throw new PedigreeInterchangeError('Analytical projection requires reviewed loss acknowledgement', [
    { code: 'ANALYTICAL_LOSS_ACKNOWLEDGEMENT_REQUIRED', path: '/allowLoss', message: 'Set allowLoss: true after reviewing field-level losses and modelling assumptions.' }, ...losses,
  ]);
  return { profileId: 'autosomal-dag-v1', profileVersion: '1.0.0', sourceSchemaVersion: document.schemaVersion,
    sourceDocumentId: document.id, scenarioId, assumptions: { ...requiredAssumptions }, rows, monozygoticGroups,
    excludedAssertions, conditionalAssertions, losses, lossless: false, retainedSource: structuredClone(document),
    inverse: 'Canonical source can be restored; a relatedness matrix or image does not uniquely identify this pedigree.' };
}
