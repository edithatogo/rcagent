import { exportProfiledPedigree, importProfiledPedigree } from './interchange-profiles.mjs';
export { PEDIGREE_INTERCHANGE_PROFILES, getPedigreeInterchangeProfile, exportProfiledPedigree, importProfiledPedigree, reconstructPedigreeFromReceipt, assessGedcomParentageAssertion } from './interchange-profiles.mjs';
import { validatePedigree } from './pedigree.mjs';

const own = (value, key) => Object.hasOwn(value, key);
const supplied = (value, key) => own(value, key) ? value[key] : undefined;
const escaped = key => String(key).replaceAll('~', '~0').replaceAll('/', '~1');
const diagnostic = (code, path, message) => ({ code, path, message });
const maxBytes = 1_048_576;

export class PedigreeInterchangeError extends Error {
  constructor(message, diagnostics = []) {
    super(message); this.name = 'PedigreeInterchangeError'; this.diagnostics = diagnostics;
  }
}

function checked(document, admission, operation = 'validate') {
  const result = validatePedigree(document, { admission, operation });
  if (!result.valid) throw new PedigreeInterchangeError('Invalid canonical pedigree', result.diagnostics);
  if (JSON.stringify(document).length > maxBytes) throw new PedigreeInterchangeError('Canonical pedigree exceeds interchange bounds');
  return document;
}

/** The canonical JSON format preserves every accepted source field. */
export function serializePedigree(document, { admission } = {}) {
  const output = `${JSON.stringify(checked(document, admission, 'serialize'), null, 2)}\n`;
  if (new TextEncoder().encode(output).length > maxBytes) throw new PedigreeInterchangeError('Serialized canonical JSON exceeds the 1,048,576-byte interchange limit');
  return output;
}

export function deserializePedigree(source, { admission } = {}) {
  if (typeof source !== 'string' || new TextEncoder().encode(source).length > maxBytes) throw new PedigreeInterchangeError('Canonical JSON must be bounded UTF-8 text');
  let value;
  try { value = JSON.parse(source); } catch { throw new PedigreeInterchangeError('Canonical pedigree JSON is invalid'); }
  return checked(value, admission, 'deserialize');
}

function leaves(value, path = '') {
  if (value !== null && typeof value === 'object') {
    const entries = Object.entries(value);
    if (!entries.length) return [path];
    return entries.flatMap(([key, item]) => leaves(item, `${path}/${escaped(key)}`));
  }
  return [path];
}

function record(value, name) {
  if (value === null || typeof value !== 'object' || Array.isArray(value)) throw new PedigreeInterchangeError(`${name} must be an object`);
  const prototype = Object.getPrototypeOf(value);
  if (prototype !== Object.prototype && prototype !== null) throw new PedigreeInterchangeError(`${name} must be a plain object`);
  return value;
}

function externalId(value, format, name) {
  if (typeof value !== 'string' || !value.length || value.length > 256 || /[\u0000-\u001f\u007f]/u.test(value)
    || (format === 'plink-fam' && /\s/u.test(value))) throw new PedigreeInterchangeError(`Invalid ${name} for ${format}`);
  return value;
}

/** Reduced formats require explicit acknowledgement of field-specific losses. */
export function exportPedigree(document, options = {}) {
  if (options && typeof options === 'object' && own(options, 'profile')) {
    record(options, 'Export options');
    if (!('profile' in options) || typeof options.profile !== 'string') throw new PedigreeInterchangeError('Profile must be a string');
    return exportProfiledPedigree(document, { ...options, profile: options.profile });
  }
  record(options, 'Export options'); checked(document, options.admission, 'export');
  const allowed = ['format', 'allowLoss', 'sexByPerson', 'parentSlots', 'externalIds', 'familyId', 'familyIds', 'conditionId', 'findingLabel', 'admission'];
  for (const key of Object.keys(options)) if (!allowed.includes(key)) throw new PedigreeInterchangeError(`Unsupported export option ${key}`);
  const format = options.format;
  if (!['plink-fam', 'phenopackets-v2'].includes(format)) throw new PedigreeInterchangeError('Export format must be plink-fam or phenopackets-v2');
  if (options.allowLoss !== undefined && typeof options.allowLoss !== 'boolean') throw new PedigreeInterchangeError('allowLoss must be boolean');
  const people = new Map(document.persons.map(person => [person.id, person]));
  const mappings = Object.fromEntries(['sexByPerson', 'parentSlots', 'externalIds', 'familyIds'].map(key => [key, record(options[key] ?? {}, key)]));
  for (const [key, mapping] of Object.entries(mappings)) for (const id of Object.keys(mapping)) {
    if (!people.has(id)) throw new PedigreeInterchangeError(`${key} references undeclared person ${id}`);
  }
  if (options.conditionId !== undefined && !(document.conditions ?? []).some(condition => condition.id === options.conditionId)) throw new PedigreeInterchangeError('Export conditionId must identify a declared condition');
  if (options.conditionId !== undefined && options.findingLabel !== undefined) throw new PedigreeInterchangeError('Select a conditionId or findingLabel, not both');
  if (options.findingLabel !== undefined && (typeof options.findingLabel !== 'string' || !options.findingLabel.length)) throw new PedigreeInterchangeError('findingLabel must be nonempty text');
  const consumed = new Set(); const losses = [];
  const externalIds = new Map(); const familyIds = new Map(); const keys = new Set();
  for (const person of document.persons) {
    const id = externalId(supplied(mappings.externalIds, person.id) ?? person.id, format, 'individual ID');
    if (id === '0') throw new PedigreeInterchangeError('Individual ID 0 is reserved for an unrepresented parent');
    const familyId = externalId(supplied(mappings.familyIds, person.id) ?? options.familyId ?? document.id, format, 'family ID');
    const key = JSON.stringify([familyId, id]);
    if (keys.has(key)) throw new PedigreeInterchangeError('External family/individual mappings must be unique');
    keys.add(key); externalIds.set(person.id, id); familyIds.set(person.id, familyId);
  }
  const persons = document.persons.map((person, index) => {
    if (externalIds.get(person.id) === person.id) consumed.add(`/persons/${index}/id`);
    const sex = supplied(mappings.sexByPerson, person.id) ?? 'unknown';
    if (!['male', 'female', 'unknown', 'other'].includes(sex)) throw new PedigreeInterchangeError('Export sex must be male, female, unknown or other');
    if (!own(mappings.sexByPerson, person.id)) losses.push(diagnostic('UNMAPPED_EXTERNAL_SEX', `/persons/${index}`, 'No external sex mapping supplied; unknown is exported without inferring from display or gender.'));
    if (sex === 'other' && format === 'plink-fam') losses.push(diagnostic('COARSENED_SEX', `/persons/${index}`, 'PLINK .fam cannot represent other sex; exported as unknown.'));
    const chosenSlots = record(supplied(mappings.parentSlots, person.id) ?? {}, `Parent slots for ${person.id}`);
    for (const slot of Object.keys(chosenSlots)) if (!['paternal', 'maternal'].includes(slot)) throw new PedigreeInterchangeError('Parent slots must be paternal or maternal');
    const slots = {}; const roleConflicts = [];
    for (const slot of ['paternal', 'maternal']) {
      const eligible = document.parentages.map((relation, i) => ({ relation, i })).filter(({ relation }) => relation.childId === person.id
        && relation.kind === 'genetic' && relation.certainty === 'reported' && !relation.hypothesisId && relation.parentId !== null);
      const specified = chosenSlots[slot];
      if (specified !== undefined && specified !== null && typeof specified !== 'string') throw new PedigreeInterchangeError('Parent slot IDs must be supplied person IDs or null');
      const candidates = specified === null ? [] : eligible.filter(({ relation }) => specified !== undefined ? relation.parentId === specified : relation.role === slot);
      if (specified !== undefined && specified !== null && candidates.length !== 1) throw new PedigreeInterchangeError('A mapped parent must have one reported genetic relationship in the source');
      if (candidates.length > 1) throw new PedigreeInterchangeError('Ambiguous parental slot requires an explicit mapping');
      const selected = candidates[0];
      if (selected) {
        if (['paternal', 'maternal'].includes(selected.relation.role) && selected.relation.role !== slot) {
          roleConflicts.push(diagnostic('CONFLICTING_PARENT_ROLE', `/parentages/${selected.i}/role`, 'The requested external parental slot conflicts with the explicit source role.'));
        }
        if (familyIds.get(selected.relation.parentId) !== familyIds.get(person.id)) throw new PedigreeInterchangeError('Reduced parent references cannot cross family IDs');
        slots[slot] = externalIds.get(selected.relation.parentId);
        for (const key of ['kind', 'certainty']) consumed.add(`/parentages/${selected.i}/${key}`);
        for (const key of ['parentId', 'childId']) {
          if (externalIds.get(selected.relation[key]) === selected.relation[key]) consumed.add(`/parentages/${selected.i}/${key}`);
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
    if (finding && ['present', 'absent'].includes(status)) consumed.add(`/persons/${index}/findings/${finding.i}/status`);
    if (status === 'uncertain') losses.push(diagnostic('COARSENED_FINDING', `/persons/${index}/findings/${finding.i}/status`, 'Uncertain finding is exported as missing, never unaffected.'));
    return { familyId: familyIds.get(person.id), individualId: externalIds.get(person.id), paternalId: slots.paternal, maternalId: slots.maternal,
      sex: { male: 'MALE', female: 'FEMALE', unknown: 'UNKNOWN_SEX', other: 'OTHER_SEX' }[sex],
      affectedStatus: status === 'present' ? 'AFFECTED' : status === 'absent' ? 'UNAFFECTED' : 'MISSING' };
  });
  for (const path of leaves(document)) if (!consumed.has(path)) losses.push(diagnostic('FIELD_NOT_REPRESENTED', path, `${format} does not retain this canonical source field; preserve the canonical JSON and this loss report.`));
  losses.sort((a, b) => a.path.localeCompare(b.path, 'en') || a.code.localeCompare(b.code, 'en'));
  if (losses.length && options.allowLoss !== true) throw new PedigreeInterchangeError('Reduced pedigree export requires allowLoss: true after reviewing its loss report', losses);
  const data = format === 'plink-fam' ? persons.map(person => [person.familyId, person.individualId, person.paternalId, person.maternalId,
    { MALE: '1', FEMALE: '2', UNKNOWN_SEX: '0', OTHER_SEX: '0' }[person.sex],
    { AFFECTED: '2', UNAFFECTED: '1', MISSING: '0' }[person.affectedStatus]].join('\t')).join('\n') + '\n' : { persons };
  return { format, data, losses, lossless: false, mediaType: format === 'plink-fam' ? 'text/plain' : 'application/json' };
}

function importedRows(input, format) {
  if (format === 'plink-fam') {
    if (typeof input !== 'string' || new TextEncoder().encode(input).length > maxBytes) throw new PedigreeInterchangeError('PLINK .fam input must be bounded text');
    return input.split(/\r?\n/u).filter(line => line.trim()).map((line, index) => {
      const values = line.trim().split(/\s+/u);
      if (values.length !== 6) throw new PedigreeInterchangeError(`PLINK .fam row ${index + 1} must contain exactly six fields; genotype-bearing PED is a different format`);
      const [familyId, individualId, paternalId, maternalId, sex, phenotype] = values;
      if (!['0', '1', '2'].includes(sex)) throw new PedigreeInterchangeError(`Unsupported PLINK sex code on row ${index + 1}`);
      if (!['-9', '0', '1', '2'].includes(phenotype)) throw new PedigreeInterchangeError(`PLINK phenotype on row ${index + 1} is not a supported categorical value; quantitative traits are not converted`);
      return { familyId, individualId, paternalId, maternalId, sex: { 0: 'UNKNOWN_SEX', 1: 'MALE', 2: 'FEMALE' }[sex],
        affectedStatus: { '-9': 'MISSING', 0: 'MISSING', 1: 'UNAFFECTED', 2: 'AFFECTED' }[phenotype] };
    });
  }
  let parsed = input;
  if (typeof input === 'string') {
    if (new TextEncoder().encode(input).length > maxBytes) throw new PedigreeInterchangeError('Phenopackets input exceeds interchange bounds');
    try { parsed = JSON.parse(input); } catch { throw new PedigreeInterchangeError('Phenopackets pedigree JSON is invalid'); }
  }
  record(parsed, 'Phenopackets pedigree');
  if (Object.keys(parsed).some(key => key !== 'persons') || !Array.isArray(parsed.persons)) throw new PedigreeInterchangeError('Supply the Phenopackets v2 Pedigree component with persons only, not an entire Phenopacket');
  return parsed.persons.map((person, index) => {
    record(person, `Phenopackets person ${index + 1}`);
    const fields = ['familyId', 'individualId', 'paternalId', 'maternalId', 'sex', 'affectedStatus'];
    if (Object.keys(person).some(key => !fields.includes(key)) || fields.some(key => !own(person, key))) throw new PedigreeInterchangeError('Phenopackets pedigree persons require exactly the six declared fields');
    const sex = Number.isInteger(person.sex) ? ['UNKNOWN_SEX', 'FEMALE', 'MALE', 'OTHER_SEX'][person.sex] : person.sex;
    const affectedStatus = Number.isInteger(person.affectedStatus) ? ['MISSING', 'UNAFFECTED', 'AFFECTED'][person.affectedStatus] : person.affectedStatus;
    if (!['UNKNOWN_SEX', 'FEMALE', 'MALE', 'OTHER_SEX'].includes(sex) || !['MISSING', 'UNAFFECTED', 'AFFECTED'].includes(affectedStatus)) throw new PedigreeInterchangeError('Unknown Phenopackets enumeration');
    return { ...person, sex, affectedStatus };
  });
}

/** Import declared synthetic records or explicitly host-admitted clinical records. */
export function importPedigree(input, options = {}) {
  if (options && typeof options === 'object' && own(options, 'profile')) {
    record(options, 'Import options');
    if (!('profile' in options) || typeof options.profile !== 'string') throw new PedigreeInterchangeError('Profile must be a string');
    return importProfiledPedigree(input, { ...options, profile: options.profile });
  }
  record(options, 'Import options');
  for (const key of Object.keys(options)) if (!['format', 'dataClassification', 'sourceLabel', 'conditionLabel', 'admission'].includes(key)) throw new PedigreeInterchangeError(`Unsupported import option ${key}`);
  const { format } = options;
  if (!['plink-fam', 'phenopackets-v2'].includes(format)) throw new PedigreeInterchangeError('Import format must be plink-fam or phenopackets-v2');
  if (!['synthetic', 'clinical'].includes(options.dataClassification)) throw new PedigreeInterchangeError('Import requires an explicit data classification; a declaration does not verify privacy');
  const rows = importedRows(input, format);
  if (!rows.length || rows.length > 200) throw new PedigreeInterchangeError('Imported pedigrees require 1 to 200 people');
  const idMap = new Map();
  rows.forEach((row, index) => {
    for (const key of ['familyId', 'individualId', 'paternalId', 'maternalId']) externalId(row[key], format, key);
    if (row.individualId === '0') throw new PedigreeInterchangeError('Individual ID 0 is reserved');
    const key = JSON.stringify([row.familyId, row.individualId]);
    if (idMap.has(key)) throw new PedigreeInterchangeError('Duplicate family/individual identity');
    idMap.set(key, `P${index + 1}`);
  });
  const sources = ['ImportedSource'];
  const document = { schemaVersion: '0.3.0', kind: 'pedigree', notationProfile: 'nsgc-pedigree-2008-2022-2025corr', dataClassification: options.dataClassification,
    id: 'ImportedFamily', title: options.dataClassification === 'synthetic' ? '[Imported synthetic pedigree]' : '[Imported clinical pedigree]',
    sources: [{ id: sources[0], label: options.sourceLabel ?? '[Supplied interchange record]', kind: options.dataClassification === 'synthetic' ? 'synthetic-fixture' : 'supplied-record' }],
    conditions: [{ id: 'ImportedCondition', label: options.conditionLabel ?? '[Supplied categorical phenotype]', sourceRefs: sources }], shadingConditions: ['ImportedCondition'],
    persons: [], unions: [], parentages: [] };
  const mappings = { sexByPerson: {}, externalIds: {}, familyIds: {}, parentSlots: {}, conditionId: 'ImportedCondition' };
  const losses = [];
  for (const [index, row] of rows.entries()) {
    const id = idMap.get(JSON.stringify([row.familyId, row.individualId]));
    mappings.sexByPerson[id] = { MALE: 'male', FEMALE: 'female', OTHER_SEX: 'other', UNKNOWN_SEX: 'unknown' }[row.sex];
    mappings.externalIds[id] = row.individualId; mappings.familyIds[id] = row.familyId; mappings.parentSlots[id] = {};
    document.persons.push({ id, label: `[Imported person ${index + 1}]`, displaySymbol: 'diamond', sourceRefs: sources,
      findings: [{ id: `ImportedFinding${index + 1}`, label: document.conditions[0].label, conditionId: 'ImportedCondition',
        status: { AFFECTED: 'present', UNAFFECTED: 'absent', MISSING: 'unknown' }[row.affectedStatus], sourceRefs: sources }] });
    losses.push(diagnostic('SOURCE_ID_MAPPING', `/persons/${index}`, 'Canonical IDs and display labels are explicit import placeholders. Preserve returned external-ID and sex mappings for interchange; display symbols do not encode imported sex.'));
    for (const slot of ['paternal', 'maternal']) {
      const external = row[`${slot}Id`];
      if (external === '0') {
        mappings.parentSlots[id][slot] = null;
        losses.push(diagnostic('PARENT_NOT_REPRESENTED', `/persons/${index}/${slot}Id`, 'External 0 means no parent is represented in the dataset; no unknown-parent person or slot is invented.'));
        continue;
      }
      const parentId = idMap.get(JSON.stringify([row.familyId, external]));
      if (!parentId) throw new PedigreeInterchangeError('An imported parent reference must identify a person represented in the same family');
      mappings.parentSlots[id][slot] = parentId;
      document.parentages.push({ id: `ImportedParentage${document.parentages.length + 1}`, kind: 'genetic', parentId, childId: id, role: slot, certainty: 'reported', sourceRefs: sources });
    }
  }
  checked(document, options.admission, 'import');
  return { format, document, mappings, losses, lossless: false };
}
