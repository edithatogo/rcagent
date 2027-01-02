import { validatePedigree } from './pedigree.mjs';
import { exportProfiledPedigree, importProfiledPedigree } from './interchange-profiles.mjs';
export { exportProfiledPedigree, importProfiledPedigree, PEDIGREE_INTERCHANGE_PROFILES, getPedigreeInterchangeProfile, reconstructPedigreeFromReceipt, assessGedcomParentageAssertion } from './interchange-profiles.mjs';

/** @typedef {import('../index.d.ts').PedigreeDocument} PedigreeDocument */
/** @typedef {import('../index.d.ts').PedigreeDiagnostic} Diagnostic */
/** @typedef {import('../index.d.ts').PedigreeInterchangeFormat} InterchangeFormat */
/** @typedef {import('../index.d.ts').PhenopacketsPedigreePerson} ExternalPerson */
/** @typedef {{familyId?: unknown, individualId?: unknown, paternalId?: unknown, maternalId?: unknown,
 * sex: ExternalPerson['sex'], affectedStatus: ExternalPerson['affectedStatus']}} ImportedRow */
/** @param {object} value @param {PropertyKey} key */
const own = (value, key) => Object.hasOwn(value, key);
/** @template T @param {Record<string, T>} value @param {string} key @returns {T | undefined} */
const supplied = (value, key) => own(value, key) ? value[key] : undefined;
/** @param {string} key */
const escaped = key => String(key).replaceAll('~', '~0').replaceAll('/', '~1');
/** @param {string} code @param {string} path @param {string} message @returns {Diagnostic} */
const diagnostic = (code, path, message) => ({ code, path, message });
const maxBytes = 1_048_576;
const parentalSlots = /** @type {const} */ (['paternal', 'maternal']);

export class PedigreeInterchangeError extends Error {
  /** @param {string} message @param {readonly Diagnostic[]} [diagnostics] */
  constructor(message, diagnostics = []) {
    super(message); this.name = 'PedigreeInterchangeError'; this.diagnostics = diagnostics;
  }
}

/** @param {unknown} document @param {import('../index.d.ts').PedigreeAdmissionPolicy | undefined} admission
 * @param {import('../index.d.ts').PedigreeOperation} [operation] @returns {PedigreeDocument}
 */
function checked(document, admission, operation = 'validate') {
  const result = validatePedigree(document, { ...(admission === undefined ? {} : { admission }), operation });
  if (!result.valid) throw new PedigreeInterchangeError('Invalid canonical pedigree', result.diagnostics);
  if (JSON.stringify(document).length > maxBytes) throw new PedigreeInterchangeError('Canonical pedigree exceeds interchange bounds');
  // The canonical validator and runtime admission have checked the complete record.
  return /** @type {PedigreeDocument} */ (document);
}

/** The canonical JSON format preserves every accepted source field.
 * @param {unknown} document @param {import('../index.d.ts').PedigreeHostOptions} [options]
 */
export function serializePedigree(document, { admission } = {}) {
  const output = `${JSON.stringify(checked(document, admission, 'serialize'), null, 2)}\n`;
  if (new TextEncoder().encode(output).length > maxBytes) throw new PedigreeInterchangeError('Serialized canonical JSON exceeds the 1,048,576-byte interchange limit');
  return output;
}

/** @param {unknown} source @param {import('../index.d.ts').PedigreeHostOptions} [options] */
export function deserializePedigree(source, { admission } = {}) {
  if (typeof source !== 'string' || new TextEncoder().encode(source).length > maxBytes) throw new PedigreeInterchangeError('Canonical JSON must be bounded UTF-8 text');
  /** @type {unknown} */
  let value;
  try { value = JSON.parse(source); } catch { throw new PedigreeInterchangeError('Canonical pedigree JSON is invalid'); }
  return checked(value, admission, 'deserialize');
}

// Shared by reduced interchange and the analytical projection; not a public package export.
/** @param {unknown} value @param {string} [path] @returns {string[]} */
export function canonicalFieldPaths(value, path = '') {
  if (value !== null && typeof value === 'object') {
    const entries = Object.entries(value);
    if (!entries.length) return [path];
    return entries.flatMap(([key, item]) => canonicalFieldPaths(item, `${path}/${escaped(key)}`));
  }
  return [path];
}

/** @param {unknown} value @param {string} name @returns {Record<string, unknown>} */
function record(value, name) {
  if (value === null || typeof value !== 'object' || Array.isArray(value)) throw new PedigreeInterchangeError(`${name} must be an object`);
  const prototype = Object.getPrototypeOf(value);
  if (prototype !== Object.prototype && prototype !== null) throw new PedigreeInterchangeError(`${name} must be a plain object`);
  return /** @type {Record<string, unknown>} */ (value);
}

/** @param {unknown} value @param {InterchangeFormat} format @param {string} name */
function externalId(value, format, name) {
  if (typeof value !== 'string' || !value.length || value.length > 256 || /[\u0000-\u001f\u007f]/u.test(value)
    || (format === 'plink-fam' && /\s/u.test(value))) throw new PedigreeInterchangeError(`Invalid ${name} for ${format}`);
  return value;
}

/** Reduced formats require explicit acknowledgement of field-specific losses.
 * @param {unknown} input @param {Partial<import('../index.d.ts').PedigreeExportOptions> | import('./interchange-profiles.mjs').ProfileOptions} [options]
 * @returns {import('../index.d.ts').PedigreeExportResult}
 */
export function exportPedigree(input, options = {}) {
  record(options, 'Export options');
  if (Object.hasOwn(options, 'profile')) {
    if (!('profile' in options) || typeof options.profile !== 'string') throw new PedigreeInterchangeError('Profile must be a string');
    return exportProfiledPedigree(input, options);
  }
  const document = checked(input, options.admission, 'export');
  const allowed = ['format', 'allowLoss', 'sexByPerson', 'parentSlots', 'externalIds', 'familyId', 'familyIds', 'conditionId', 'findingLabel', 'admission'];
  for (const key of Object.keys(options)) if (!allowed.includes(key)) throw new PedigreeInterchangeError(`Unsupported export option ${key}`);
  const format = options.format;
  if (format !== 'plink-fam' && format !== 'phenopackets-v2') throw new PedigreeInterchangeError('Export format must be plink-fam or phenopackets-v2');
  if (options.allowLoss !== undefined && typeof options.allowLoss !== 'boolean') throw new PedigreeInterchangeError('allowLoss must be boolean');
  const people = new Map(document.persons.map(person => [person.id, person]));
  const mappings = { sexByPerson: record(options.sexByPerson ?? {}, 'sexByPerson'),
    parentSlots: record(options.parentSlots ?? {}, 'parentSlots'), externalIds: record(options.externalIds ?? {}, 'externalIds'),
    familyIds: record(options.familyIds ?? {}, 'familyIds') };
  for (const [key, mapping] of Object.entries(mappings)) for (const id of Object.keys(mapping)) {
    if (!people.has(id)) throw new PedigreeInterchangeError(`${key} references undeclared person ${id}`);
  }
  if (options.conditionId !== undefined && !(document.conditions ?? []).some(condition => condition.id === options.conditionId)) throw new PedigreeInterchangeError('Export conditionId must identify a declared condition');
  if (options.conditionId !== undefined && options.findingLabel !== undefined) throw new PedigreeInterchangeError('Select a conditionId or findingLabel, not both');
  if (options.findingLabel !== undefined && (typeof options.findingLabel !== 'string' || !options.findingLabel.length)) throw new PedigreeInterchangeError('findingLabel must be nonempty text');
  /** @type {Set<string>} */
  const consumed = new Set();
  /** @type {Diagnostic[]} */
  const losses = [];
  /** @type {Map<string, string>} */
  const externalIds = new Map();
  /** @type {Map<string, string>} */
  const familyIds = new Map();
  /** @type {Set<string>} */
  const keys = new Set();
  for (const person of document.persons) {
    const id = externalId(supplied(mappings.externalIds, person.id) ?? person.id, format, 'individual ID');
    if (id === '0') throw new PedigreeInterchangeError('Individual ID 0 is reserved for an unrepresented parent');
    const familyId = externalId(supplied(mappings.familyIds, person.id) ?? options.familyId ?? document.id, format, 'family ID');
    const key = JSON.stringify([familyId, id]);
    if (keys.has(key)) throw new PedigreeInterchangeError('External family/individual mappings must be unique');
    keys.add(key); externalIds.set(person.id, id); familyIds.set(person.id, familyId);
  }
  const persons = document.persons.map(/** @returns {ExternalPerson} */ (person, index) => {
    if (externalIds.get(person.id) === person.id) consumed.add(`/persons/${index}/id`);
    const sex = supplied(mappings.sexByPerson, person.id) ?? 'unknown';
    if (sex !== 'male' && sex !== 'female' && sex !== 'unknown' && sex !== 'other') throw new PedigreeInterchangeError('Export sex must be male, female, unknown or other');
    if (!own(mappings.sexByPerson, person.id)) losses.push(diagnostic('UNMAPPED_EXTERNAL_SEX', `/persons/${index}`, 'No external sex mapping supplied; unknown is exported without inferring from display or gender.'));
    if (sex === 'other' && format === 'plink-fam') losses.push(diagnostic('COARSENED_SEX', `/persons/${index}`, 'PLINK .fam cannot represent other sex; exported as unknown.'));
    const chosenSlots = record(supplied(mappings.parentSlots, person.id) ?? {}, `Parent slots for ${person.id}`);
    for (const slot of Object.keys(chosenSlots)) if (!['paternal', 'maternal'].includes(slot)) throw new PedigreeInterchangeError('Parent slots must be paternal or maternal');
    const slots = { paternal: '0', maternal: '0' };
    /** @type {Diagnostic[]} */
    const roleConflicts = [];
    for (const slot of parentalSlots) {
      const eligible = document.parentages.map((relation, i) => ({ relation, i })).filter(({ relation }) => relation.childId === person.id
        && relation.kind === 'genetic' && relation.certainty === 'reported' && !relation.hypothesisId && relation.parentId !== null);
      const specified = chosenSlots[slot];
      if (specified !== undefined && specified !== null && typeof specified !== 'string') throw new PedigreeInterchangeError('Parent slot IDs must be supplied person IDs or null');
      const candidates = specified === null ? [] : eligible.filter(({ relation }) => specified !== undefined ? relation.parentId === specified : relation.role === slot);
      if (specified !== undefined && specified !== null && candidates.length !== 1) throw new PedigreeInterchangeError('A mapped parent must have one reported genetic relationship in the source');
      if (candidates.length > 1) throw new PedigreeInterchangeError('Ambiguous parental slot requires an explicit mapping');
      const selected = candidates[0];
      if (selected) {
        if (['paternal', 'maternal'].includes(selected.relation.role ?? '') && selected.relation.role !== slot) {
          roleConflicts.push(diagnostic('CONFLICTING_PARENT_ROLE', `/parentages/${selected.i}/role`, 'The requested external parental slot conflicts with the explicit source role.'));
        }
        if (selected.relation.parentId === null) throw new PedigreeInterchangeError('A mapped parent must have one reported genetic relationship in the source');
        if (familyIds.get(selected.relation.parentId) !== familyIds.get(person.id)) throw new PedigreeInterchangeError('Reduced parent references cannot cross family IDs');
        slots[slot] = externalId(externalIds.get(selected.relation.parentId), format, 'individual ID');
        for (const key of ['kind', 'certainty']) consumed.add(`/parentages/${selected.i}/${key}`);
        for (const key of /** @type {const} */ (['parentId', 'childId'])) {
          const id = selected.relation[key];
          if (id !== null && externalIds.get(id) === id) consumed.add(`/parentages/${selected.i}/${key}`);
        }
        if (selected.relation.role === slot) consumed.add(`/parentages/${selected.i}/role`);
      } else slots[slot] = '0';
    }
    if (slots.paternal !== '0' && slots.paternal === slots.maternal) throw new PedigreeInterchangeError('Reduced paternal and maternal slots must identify different people');
    if (roleConflicts.length) throw new PedigreeInterchangeError('A mapped parental slot cannot contradict the supplied genetic role', roleConflicts);
    const candidates = (person.findings ?? []).map((finding, i) => ({ finding, i })).filter(({ finding }) => options.conditionId !== undefined
      ? finding.conditionId === options.conditionId : options.findingLabel !== undefined && finding.label === options.findingLabel);
    if (candidates.length > 1) throw new PedigreeInterchangeError('Multiple source findings match the requested reduced phenotype');
    const finding = candidates[0];
    const status = finding?.finding.status;
    if (finding && ['present', 'absent'].includes(status ?? '')) consumed.add(`/persons/${index}/findings/${finding.i}/status`);
    if (finding && status === 'uncertain') losses.push(diagnostic('COARSENED_FINDING', `/persons/${index}/findings/${finding.i}/status`, 'Uncertain finding is exported as missing, never unaffected.'));
    return { familyId: externalId(familyIds.get(person.id), format, 'family ID'), individualId: externalId(externalIds.get(person.id), format, 'individual ID'), paternalId: slots.paternal, maternalId: slots.maternal,
      sex: (/** @type {const} */ ({ male: 'MALE', female: 'FEMALE', unknown: 'UNKNOWN_SEX', other: 'OTHER_SEX' }))[sex],
      affectedStatus: status === 'present' ? 'AFFECTED' : status === 'absent' ? 'UNAFFECTED' : 'MISSING' };
  });
  for (const path of canonicalFieldPaths(document)) if (!consumed.has(path)) losses.push(diagnostic('FIELD_NOT_REPRESENTED', path, `${format} does not retain this canonical source field; preserve the canonical JSON and this loss report.`));
  losses.sort((a, b) => a.path.localeCompare(b.path, 'en') || a.code.localeCompare(b.code, 'en'));
  if (losses.length && options.allowLoss !== true) throw new PedigreeInterchangeError('Reduced pedigree export requires allowLoss: true after reviewing its loss report', losses);
  const data = format === 'plink-fam' ? persons.map(person => [person.familyId, person.individualId, person.paternalId, person.maternalId,
    { MALE: '1', FEMALE: '2', UNKNOWN_SEX: '0', OTHER_SEX: '0' }[person.sex],
    { AFFECTED: '2', UNAFFECTED: '1', MISSING: '0' }[person.affectedStatus]].join('\t')).join('\n') + '\n' : { persons };
  return { format, data, losses, lossless: false, mediaType: format === 'plink-fam' ? 'text/plain' : 'application/json' };
}

/** @param {unknown} input @param {InterchangeFormat} format @returns {ImportedRow[]} */
function importedRows(input, format) {
  if (format === 'plink-fam') {
    if (typeof input !== 'string' || new TextEncoder().encode(input).length > maxBytes) throw new PedigreeInterchangeError('PLINK .fam input must be bounded text');
    return input.split(/\r?\n/u).filter(line => line.trim()).map((line, index) => {
      const values = line.trim().split(/\s+/u);
      if (values.length !== 6) throw new PedigreeInterchangeError(`PLINK .fam row ${index + 1} must contain exactly six fields; genotype-bearing PED is a different format`);
      const [familyId, individualId, paternalId, maternalId, sex, phenotype] = /** @type {[string, string, string, string, string, string]} */ (values);
      if (sex !== '0' && sex !== '1' && sex !== '2') throw new PedigreeInterchangeError(`Unsupported PLINK sex code on row ${index + 1}`);
      if (phenotype !== '-9' && phenotype !== '0' && phenotype !== '1' && phenotype !== '2') throw new PedigreeInterchangeError(`PLINK phenotype on row ${index + 1} is not a supported categorical value; quantitative traits are not converted`);
      return { familyId, individualId, paternalId, maternalId, sex: (/** @type {const} */ ({ 0: 'UNKNOWN_SEX', 1: 'MALE', 2: 'FEMALE' }))[sex],
        affectedStatus: (/** @type {const} */ ({ '-9': 'MISSING', 0: 'MISSING', 1: 'UNAFFECTED', 2: 'AFFECTED' }))[phenotype] };
    });
  }
  let parsed = input;
  if (typeof input === 'string') {
    if (new TextEncoder().encode(input).length > maxBytes) throw new PedigreeInterchangeError('Phenopackets input exceeds interchange bounds');
    try { parsed = JSON.parse(input); } catch { throw new PedigreeInterchangeError('Phenopackets pedigree JSON is invalid'); }
  }
  const pedigree = record(parsed, 'Phenopackets pedigree');
  if (Object.keys(pedigree).some(key => key !== 'persons') || !Array.isArray(pedigree.persons)) throw new PedigreeInterchangeError('Supply the Phenopackets v2 Pedigree component with persons only, not an entire Phenopacket');
  return (/** @type {unknown[]} */ (pedigree.persons)).map((inputPerson, index) => {
    const person = record(inputPerson, `Phenopackets person ${index + 1}`);
    const fields = ['familyId', 'individualId', 'paternalId', 'maternalId', 'sex', 'affectedStatus'];
    if (Object.keys(person).some(key => !fields.includes(key)) || fields.some(key => !own(person, key))) throw new PedigreeInterchangeError('Phenopackets pedigree persons require exactly the six declared fields');
    const sex = typeof person.sex === 'number' && Number.isInteger(person.sex) ? ['UNKNOWN_SEX', 'FEMALE', 'MALE', 'OTHER_SEX'][person.sex] : person.sex;
    const affectedStatus = typeof person.affectedStatus === 'number' && Number.isInteger(person.affectedStatus) ? ['MISSING', 'UNAFFECTED', 'AFFECTED'][person.affectedStatus] : person.affectedStatus;
    if ((sex !== 'UNKNOWN_SEX' && sex !== 'FEMALE' && sex !== 'MALE' && sex !== 'OTHER_SEX') || (affectedStatus !== 'MISSING' && affectedStatus !== 'UNAFFECTED' && affectedStatus !== 'AFFECTED')) throw new PedigreeInterchangeError('Unknown Phenopackets enumeration');
    // Preserve the source's own enumerable fields. Identifiers remain unknown,
    // and an omitted/non-enumerable identifier fails the externalId checks below.
    return { ...person, sex, affectedStatus };
  });
}

/** Import declared synthetic records or explicitly host-admitted clinical records.
 * @param {unknown} input @param {Partial<import('../index.d.ts').PedigreeImportOptions> | import('./interchange-profiles.mjs').ProfileOptions} [options]
 * @returns {import('../index.d.ts').PedigreeImportResult}
 */
export function importPedigree(input, options = {}) {
  record(options, 'Import options');
  if (Object.hasOwn(options, 'profile')) {
    if (!('profile' in options) || typeof options.profile !== 'string') throw new PedigreeInterchangeError('Profile must be a string');
    if (options.dataClassification !== 'synthetic' && options.dataClassification !== 'clinical') throw new PedigreeInterchangeError('Import requires an explicit data classification; a declaration does not verify privacy');
    return importProfiledPedigree(input, { ...options, dataClassification: options.dataClassification });
  }
  const result = decodeReducedImport(input, options);
  checked(result.document, options.admission, 'import');
  return result;
}

/** Internal construction only. Public callers must validate and admit the final
 * canonical representation before returning it. Not a package-root export.
 * @param {unknown} input @param {Partial<import('../index.d.ts').PedigreeImportOptions>} options
 * @returns {import('../index.d.ts').PedigreeImportResult}
 */
export function decodeReducedImport(input, options) {
  record(options, 'Import options');
  for (const key of Object.keys(options)) if (!['format', 'dataClassification', 'sourceLabel', 'conditionLabel', 'admission'].includes(key)) throw new PedigreeInterchangeError(`Unsupported import option ${key}`);
  const { format } = options;
  if (format !== 'plink-fam' && format !== 'phenopackets-v2') throw new PedigreeInterchangeError('Import format must be plink-fam or phenopackets-v2');
  if (options.dataClassification !== 'synthetic' && options.dataClassification !== 'clinical') throw new PedigreeInterchangeError('Import requires an explicit data classification; a declaration does not verify privacy');
  const rawRows = importedRows(input, format);
  if (!rawRows.length || rawRows.length > 200) throw new PedigreeInterchangeError('Imported pedigrees require 1 to 200 people');
  /** @type {Map<string, string>} */
  const idMap = new Map();
  const rows = rawRows.map((raw, index) => {
    const row = { ...raw, familyId: externalId(raw.familyId, format, 'familyId'),
      individualId: externalId(raw.individualId, format, 'individualId'), paternalId: externalId(raw.paternalId, format, 'paternalId'), maternalId: externalId(raw.maternalId, format, 'maternalId') };
    if (row.individualId === '0') throw new PedigreeInterchangeError('Individual ID 0 is reserved');
    const key = JSON.stringify([row.familyId, row.individualId]);
    if (idMap.has(key)) throw new PedigreeInterchangeError('Duplicate family/individual identity');
    idMap.set(key, `P${index + 1}`);
    return row;
  });
  const sourceId = 'ImportedSource'; const sources = [sourceId];
  const conditionLabel = options.conditionLabel ?? '[Supplied categorical phenotype]';
  /** @type {PedigreeDocument} */
  const document = { schemaVersion: '0.3.0', kind: 'pedigree', notationProfile: 'nsgc-pedigree-2008-2022-2025corr', dataClassification: options.dataClassification,
    id: 'ImportedFamily', title: options.dataClassification === 'synthetic' ? '[Imported synthetic pedigree]' : '[Imported clinical pedigree]',
    sources: [{ id: sourceId, label: options.sourceLabel ?? '[Supplied interchange record]', kind: options.dataClassification === 'synthetic' ? 'synthetic-fixture' : 'supplied-record' }],
    conditions: [{ id: 'ImportedCondition', label: conditionLabel, sourceRefs: sources }], shadingConditions: ['ImportedCondition'],
    persons: [], unions: [], parentages: [] };
  /** @type {Required<Pick<import('../index.d.ts').PedigreeInterchangeMappings, 'sexByPerson' | 'externalIds' | 'familyIds' | 'parentSlots'>> & {conditionId: string}} */
  const mappings = { sexByPerson: {}, externalIds: {}, familyIds: {}, parentSlots: {}, conditionId: 'ImportedCondition' };
  /** @type {Diagnostic[]} */
  const losses = [];
  for (const [index, row] of rows.entries()) {
    const id = idMap.get(JSON.stringify([row.familyId, row.individualId]));
    if (id === undefined) throw new PedigreeInterchangeError('An imported person requires a checked canonical identity');
    mappings.sexByPerson[id] = (/** @type {const} */ ({ MALE: 'male', FEMALE: 'female', OTHER_SEX: 'other', UNKNOWN_SEX: 'unknown' }))[row.sex];
    /** @type {{paternal?: string | null, maternal?: string | null}} */
    const slots = {};
    mappings.externalIds[id] = row.individualId; mappings.familyIds[id] = row.familyId; mappings.parentSlots[id] = slots;
    document.persons.push({ id, label: `[Imported person ${index + 1}]`, displaySymbol: 'diamond', sourceRefs: sources,
      findings: [{ id: `ImportedFinding${index + 1}`, label: conditionLabel, conditionId: 'ImportedCondition',
        status: (/** @type {const} */ ({ AFFECTED: 'present', UNAFFECTED: 'absent', MISSING: 'unknown' }))[row.affectedStatus], sourceRefs: sources }] });
    losses.push(diagnostic('SOURCE_ID_MAPPING', `/persons/${index}`, 'Canonical IDs and display labels are explicit import placeholders. Preserve returned external-ID and sex mappings for interchange; display symbols do not encode imported sex.'));
    for (const slot of parentalSlots) {
      const external = row[`${slot}Id`];
      if (external === '0') {
        slots[slot] = null;
        losses.push(diagnostic('PARENT_NOT_REPRESENTED', `/persons/${index}/${slot}Id`, 'External 0 means no parent is represented in the dataset; no unknown-parent person or slot is invented.'));
        continue;
      }
      const parentId = idMap.get(JSON.stringify([row.familyId, external]));
      if (!parentId) throw new PedigreeInterchangeError('An imported parent reference must identify a person represented in the same family');
      slots[slot] = parentId;
      document.parentages.push({ id: `ImportedParentage${document.parentages.length + 1}`, kind: 'genetic', parentId, childId: id, role: slot, certainty: 'reported', sourceRefs: sources });
    }
  }
  return { format, document, mappings, losses, lossless: false };
}
