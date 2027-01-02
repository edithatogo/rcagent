// @ts-check
import { validatePedigree } from './pedigree.mjs';
import { exportPedigree, importPedigree, decodeReducedImport, PedigreeInterchangeError } from './interchange.mjs';
/** @typedef {import('../index.d.ts').PedigreeDocument} Document */
/** @typedef {import('../index.d.ts').PedigreeHostOptions} HostOptions */
/** @typedef {import('../index.d.ts').PedigreeExportOptions} ExportOptions */
/** @typedef {import('../index.d.ts').PedigreeImportOptions} ImportOptions */
/** @typedef {import('../index.d.ts').PedigreeExportResult} ExportResult */
/** @typedef {import('../index.d.ts').PedigreeImportResult} ImportResult */
/** @typedef {{traitId:string,unit:string,missingValue:number,valuesByPerson?:Record<string,number|null>,sourceRefs?:string[]}} Quantitative */
/** @typedef {Partial<ExportOptions & ImportOptions> & {profile:string,revision?:number,quantitative?:Quantitative}} ProfileOptions */
/** @typedef {ProfileOptions & Pick<ImportOptions,'dataClassification'>} ProfileImportOptions */
/** @typedef {{schemaVersion:string,profile:string,profileRevision:number,sourceSchemaVersion:string,nativeTargetLossless:boolean,equality:string,canonicalSource:Document,mappings:Partial<ExportOptions>,quantitative?:Quantitative,losses:import('../index.d.ts').PedigreeDiagnostic[]}} ConversionReceipt */
/** @typedef {ExportResult & {profile:string,profileRevision:number,receipt:ConversionReceipt}} ProfiledExportResult */
/** @typedef {ImportResult & {profile:string,profileRevision:number,sourcePreserved:unknown,limits:string,quantitative?:Quantitative}} ProfiledImportResult */
/** @typedef {{profile:string,dataClassification:string,familyId:string,childId:string,familyRolePointers:Partial<Record<'HUSB'|'WIFE',string>>,pedigree:string,sourceRefs:string[]}} GedcomAssertion */
const maxBytes = 1_048_576;
const maxReceiptBytes = 4 * maxBytes;
/** @param {object} value @param {PropertyKey} key */
const own = (value, key) => Object.hasOwn(value, key);
/** @param {string} code @param {string} path @param {string} message */
const diagnostic = (code, path, message) => ({ code, path, message });
/** @param {unknown} value @param {string} name @returns {Record<string,unknown>} */
function record(value, name) {
  if (!value || typeof value !== 'object' || Array.isArray(value) || ![Object.prototype, null].includes(Object.getPrototypeOf(value))) throw new PedigreeInterchangeError(`${name} must be a plain object`);
  return /** @type {Record<string,unknown>} */ (value);
}
/** @param {Document} document @param {HostOptions['admission']} admission @param {'import'|'export'} operation */
function checked(document, admission, operation) {
  const validation = validatePedigree(document, { ...(admission === undefined ? {} : { admission }), operation });
  if (!validation.valid) throw new PedigreeInterchangeError('Invalid canonical pedigree', validation.diagnostics);
  if (new TextEncoder().encode(JSON.stringify(document)).length > maxBytes) throw new PedigreeInterchangeError('Canonical receipt exceeds UTF-8 interchange bounds');
}
/** @param {unknown} value @param {string} format @param {string} name */
function externalId(value, format, name) {
  if (typeof value !== 'string' || !value.length || value.length > 256 || /[\u0000-\u001f\u007f]/u.test(value)) throw new PedigreeInterchangeError(`Invalid ${name} for ${format}`);
}
/** JSON value equality ignores object property order and retains array order. @param {unknown} a @param {unknown} b @returns {boolean} */
function jsonEqual(a, b) {
  if (a === b) return true;
  if (a === null || b === null || typeof a !== 'object' || typeof b !== 'object') return false;
  if (Array.isArray(a) || Array.isArray(b)) return Array.isArray(a) && Array.isArray(b) && a.length === b.length && a.every((v, i) => jsonEqual(v, b[i]));
  const left = record(a, 'JSON value'); const right = record(b, 'JSON value');
  return Object.keys(left).length === Object.keys(right).length && Object.keys(left).every(k => own(right, k) && jsonEqual(left[k], right[k]));
}
/** Named capabilities; unsupported entries are not successful empty adapters. */
export const PEDIGREE_INTERCHANGE_PROFILES = Object.freeze([
  Object.freeze({ id: 'plink-fam-categorical-v1', revision: 1, format: 'plink-fam', state: 'supported', scope: 'Six columns; one categorical finding', source: 'https://www.cog-genomics.org/plink/1.9/formats#fam' }),
  Object.freeze({ id: 'plink-fam-quantitative-v1', revision: 1, format: 'plink-fam', state: 'supported', scope: 'Six columns; quantitative sidecar and explicit missing sentinel', source: 'https://www.cog-genomics.org/plink/1.9/formats#fam' }),
  Object.freeze({ id: 'phenopackets-v2-pedigree-json-v1', revision: 1, format: 'phenopackets-v2', state: 'supported', scope: 'Six-field Pedigree component; JSON enum strings', source: 'https://github.com/ga4gh/phenopacket-schema/tree/dd70d53b2c1dfd5ab6ac25b1b4b422b7be90a6ae' }),
  Object.freeze({ id: 'phenopackets-v2-pedigree-compatible-v1', revision: 1, format: 'phenopackets-v2', state: 'supported', scope: 'Existing component numeric enum import compatibility', source: 'https://phenopacket-schema.readthedocs.io/en/stable/pedigree.html' }),
  Object.freeze({ id: 'plink-ped-map-v1', revision: 1, format: null, state: 'unsupported', scope: 'Genotype-bearing PED/MAP is not FAM', source: 'https://www.cog-genomics.org/plink/1.9/formats#ped' }),
  Object.freeze({ id: 'phenopackets-v2-full-v1', revision: 1, format: null, state: 'unsupported', scope: 'Complete Phenopacket/Family validation is not component validation', source: 'https://phenopacket-schema.readthedocs.io/en/stable/index.html' }),
  Object.freeze({ id: 'gedcom7-full-v1', revision: 1, format: null, state: 'unsupported', scope: 'GEDCOM 7.0.18 full parsing unsupported; assertion review separate', source: 'https://gedcom.io/specifications/FamilySearchGEDCOMv7.html' }),
  Object.freeze({ id: 'fhir-r5-family-history-v1', revision: 1, format: null, state: 'unsupported', scope: 'FHIR R5 5.0.0 FamilyMemberHistory', source: 'https://hl7.org/fhir/R5/familymemberhistory.html' }),
  Object.freeze({ id: 'ga4gh-fhir-pedigree-0.1-v1', revision: 1, format: null, state: 'unsupported', scope: 'Experimental draft 0.1.0 CI build on FHIR 4.0.1; not normative', source: 'https://ga4gh.github.io/pedigree-fhir-ig/' }),
]);

/** @param {string} id */
export function getPedigreeInterchangeProfile(id) {
  const profile = PEDIGREE_INTERCHANGE_PROFILES.find(item => item.id === id);
  if (!profile) throw new PedigreeInterchangeError('Unknown exact interchange profile', [diagnostic('UNSUPPORTED_PROFILE', '/profile', 'No conversion performed.')]);
  return { ...profile };
}

/** @param {ProfileOptions} options @param {'import'|'export'} operation */
function profileOptions(options, operation) {
  record(options, 'Profile options');
  const { profile: id, revision = 1, quantitative, ...base } = options;
  const profile = getPedigreeInterchangeProfile(id);
  if (revision !== profile.revision || profile.state !== 'supported') throw new PedigreeInterchangeError('Unsupported profile or revision', [diagnostic('UNSUPPORTED_PROFILE', '/profile', profile.scope)]);
  if (base.format !== undefined && base.format !== profile.format) throw new PedigreeInterchangeError('Format contradicts explicit profile');
  if (profile.format !== 'plink-fam' && profile.format !== 'phenopackets-v2') throw new PedigreeInterchangeError('Unsupported profile format');
  base.format = profile.format;
  const isQuantitative = id === 'plink-fam-quantitative-v1';
  if (!isQuantitative && quantitative !== undefined) throw new PedigreeInterchangeError('Quantitative data requires its quantitative profile');
  if (isQuantitative && (base.conditionId !== undefined || base.findingLabel !== undefined || base.conditionLabel !== undefined)) throw new PedigreeInterchangeError('Quantitative traits are separate from categorical findings');
  if (isQuantitative) {
    record(quantitative, 'quantitative');
    if (!quantitative) throw new PedigreeInterchangeError('Quantitative metadata is required');
    const keys = operation === 'export' ? ['traitId', 'unit', 'missingValue', 'valuesByPerson', 'sourceRefs'] : ['traitId', 'unit', 'missingValue'];
    if (Object.keys(quantitative).some(key => !keys.includes(key)) || keys.some(key => !own(quantitative, key))) throw new PedigreeInterchangeError('Quantitative profile requires its exact declared fields');
    for (const value of [quantitative.traitId, quantitative.unit]) if (typeof value !== 'string' || !value.trim() || value.length > 256) throw new PedigreeInterchangeError('Quantitative trait identity and unit must be bounded text');
    if (!Number.isSafeInteger(quantitative.missingValue) || quantitative.missingValue >= 0) throw new PedigreeInterchangeError('Quantitative missingValue must be an explicit negative safe integer sentinel');
  }
  return { profile, base, quantitative, isQuantitative };
}

/** Canonical sidecar permits source reconstruction; the native target stays lossy. @param {unknown} input @param {ProfileOptions} options @returns {ProfiledExportResult} */
export function exportProfiledPedigree(input, options) {
  const { profile, base, quantitative, isQuantitative } = profileOptions(options, 'export');
  if (base.allowLoss !== undefined && typeof base.allowLoss !== 'boolean') throw new PedigreeInterchangeError('allowLoss must be boolean');
  const result = /** @type {ExportResult} */ (exportPedigree(input, { ...base, allowLoss: true }));
  // The legacy adapter has validated and admitted the complete canonical source.
  const document = /** @type {Document} */ (input);
  const unsupported = document.parentages.flatMap((relation, index) => relation.kind === 'genetic' && relation.certainty === 'reported' && !relation.hypothesisId
    && ['mitochondrial', 'embryo'].includes(relation.contribution ?? '')
    ? [diagnostic('UNSUPPORTED_GENETIC_CONTRIBUTION', `/parentages/${index}/contribution`, 'This named reduced profile abstains: mitochondrial-only or embryo contribution must not become an ordinary nuclear parent slot. Preserve the canonical assertion.')] : []);
  if (unsupported.length) throw new PedigreeInterchangeError('Named profile cannot represent supplied genetic contribution', unsupported);
  const canonical = JSON.stringify(document);
  if (new TextEncoder().encode(canonical).length > maxBytes) throw new PedigreeInterchangeError('Canonical receipt exceeds UTF-8 interchange bounds');
  /** @type {Quantitative|undefined} */ let quantitativeReceipt;
  if (isQuantitative) {
    if (!quantitative || typeof result.data !== 'string') throw new PedigreeInterchangeError('Quantitative FAM metadata and text are required');
    const values = record(quantitative.valuesByPerson, 'valuesByPerson');
    const ids = document.persons.map(p => p.id);
    if (Object.keys(values).length !== ids.length || Object.keys(values).some(id => !ids.includes(id))) throw new PedigreeInterchangeError('Supply exactly one quantitative value or null for every person');
    if (!Array.isArray(quantitative.sourceRefs) || !quantitative.sourceRefs.length || quantitative.sourceRefs.length > 16 || new Set(quantitative.sourceRefs).size !== quantitative.sourceRefs.length
      || quantitative.sourceRefs.some(id => !document.sources.some(s => s.id === id))) throw new PedigreeInterchangeError('Quantitative sourceRefs must contain 1–16 unique declared sources');
    for (const value of Object.values(values)) if (value !== null && (typeof value !== 'number' || !Number.isFinite(value) || value === quantitative.missingValue)) throw new PedigreeInterchangeError('Quantitative values must be finite numbers or explicit null; sentinel collision is not permitted');
    result.data = result.data.trimEnd().split('\n').map((line, index) => {
      const id = ids[index]; if (id === undefined) throw new PedigreeInterchangeError('Quantitative row identity mismatch');
      const fields = line.split('\t'); fields[5] = String(values[id] ?? quantitative.missingValue); return fields.join('\t');
    }).join('\n') + '\n';
    quantitativeReceipt = structuredClone(quantitative);
    result.losses.push(diagnostic('QUANTITATIVE_METADATA_SIDECAR', '/quantitative', 'FAM values require a sidecar for trait, unit, provenance and missing policy. Use an explicit quantitative loader; 0/1/2 must not be autodetected as categorical.'));
  }
  const mappings = Object.fromEntries(Object.entries(base).filter(([key]) => !['allowLoss', 'admission', 'format'].includes(key)));
  if (result.losses.length && base.allowLoss !== true) throw new PedigreeInterchangeError('Profile export requires allowLoss: true after reviewing all losses', result.losses);
  const profiled = { ...result, profile: profile.id, profileRevision: profile.revision,
    receipt: { schemaVersion: 'pedigree-conversion-receipt/1', profile: profile.id, profileRevision: profile.revision,
      sourceSchemaVersion: document.schemaVersion, nativeTargetLossless: false, equality: 'canonical-json-value-equality-with-sidecar',
      canonicalSource: JSON.parse(canonical), mappings: structuredClone(mappings),
      ...(quantitativeReceipt ? { quantitative: quantitativeReceipt } : {}), losses: structuredClone(result.losses) } };
  if (new TextEncoder().encode(JSON.stringify(profiled.receipt)).length > maxReceiptBytes) throw new PedigreeInterchangeError('Conversion receipt exceeds 4,194,304 UTF-8 bytes');
  return profiled;
}

/** @param {unknown} input @param {ProfileImportOptions} options @returns {ProfiledImportResult} */
export function importProfiledPedigree(input, options) {
  const { profile, base, quantitative, isQuantitative } = profileOptions(options, 'import');
  let source = input;
  /** @type {(number|null)[]} */ const values = [];
  if (profile.id === 'phenopackets-v2-pedigree-json-v1') {
    if (typeof source === 'string') {
      if (new TextEncoder().encode(source).length > maxBytes) throw new PedigreeInterchangeError('Phenopackets input exceeds interchange bounds');
      try { source = JSON.parse(source); } catch { throw new PedigreeInterchangeError('Phenopackets pedigree JSON is invalid'); }
    }
    const component = record(source, 'Pedigree component');
    if (Array.isArray(component.persons) && component.persons.some(p => { const person = record(p, 'Pedigree person'); return typeof person.sex !== 'string' || typeof person.affectedStatus !== 'string'; })) throw new PedigreeInterchangeError('Strict Phenopackets JSON profile requires enum strings, not PLINK or Protobuf numbers');
  }
  if (isQuantitative) {
    if (typeof source !== 'string' || new TextEncoder().encode(source).length > maxBytes) throw new PedigreeInterchangeError('Quantitative FAM requires bounded UTF-8 text');
    if (!quantitative) throw new PedigreeInterchangeError('Quantitative metadata is required');
    source = source.split(/\r?\n/u).filter(line => line.trim()).map(line => {
      const fields = line.trim().split(/\s+/u);
      if (fields.length !== 6 || fields[5] === undefined || !/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/u.test(fields[5]) || !Number.isFinite(Number(fields[5]))) throw new PedigreeInterchangeError('Quantitative FAM needs six fields and a finite decimal trait');
      const number = Number(fields[5]); values.push(number === quantitative.missingValue ? null : number);
      fields[5] = '0'; return fields.join('\t');
    }).join('\n');
  }
  // A quantitative transformation must finish before the one public admission.
  const result = /** @type {ImportResult} */ (isQuantitative ? decodeReducedImport(source, base) : importPedigree(source, base));
  /** @type {Quantitative|undefined} */ let quantitativeResult;
  if (isQuantitative) {
    // Remove legacy categorical placeholders: numbers are not condition findings.
    delete result.document.conditions; delete result.document.shadingConditions;
    for (const p of result.document.persons) delete p.findings;
    delete result.mappings.conditionId;
    if (!quantitative) throw new PedigreeInterchangeError('Quantitative metadata is required');
    quantitativeResult = { ...structuredClone(quantitative), valuesByPerson: Object.fromEntries(result.document.persons.map((p, i) => {
      const value = values[i]; if (value === undefined) throw new PedigreeInterchangeError('Quantitative import row identity mismatch');
      return [p.id, value];
    })), sourceRefs: ['ImportedSource'] };
    result.losses.push(diagnostic('QUANTITATIVE_METADATA_SIDECAR', '/quantitative', 'Numbers and supplied trait metadata remain a sidecar, not categorical findings.'));
    checked(result.document, base.admission, 'import');
  }
  return { ...result, ...(quantitativeResult ? { quantitative: quantitativeResult } : {}), profile: profile.id, profileRevision: profile.revision, sourcePreserved: structuredClone(input),
    limits: 'Reduced input cannot reconstruct omitted canonical identities, findings, relationships, uncertainty or provenance.' };
}

/** Recompute the projection to check receipt consistency; not authentication. @param {unknown} data @param {ConversionReceipt} receipt @param {HostOptions} options */
export function reconstructPedigreeFromReceipt(data, receipt, { admission } = {}) {
  record(receipt, 'Conversion receipt');
  if (new TextEncoder().encode(JSON.stringify(receipt)).length > maxReceiptBytes) throw new PedigreeInterchangeError('Conversion receipt exceeds 4,194,304 UTF-8 bytes');
  if (receipt.schemaVersion !== 'pedigree-conversion-receipt/1') throw new PedigreeInterchangeError('Unsupported receipt version');
  checked(receipt.canonicalSource, admission, 'import');
  const replay = exportProfiledPedigree(receipt.canonicalSource, { ...receipt.mappings, profile: receipt.profile, revision: receipt.profileRevision,
    ...(receipt.quantitative ? { quantitative: receipt.quantitative } : {}), allowLoss: true, ...(admission ? { admission } : {}) });
  if (!jsonEqual(replay.data, data) || !jsonEqual(replay.receipt, receipt)) throw new PedigreeInterchangeError('Receipt does not match target data and canonical source');
  return structuredClone(receipt.canonicalSource);
}

/** Review a bounded already-parsed GEDCOM assertion; not a GEDCOM file importer. @param {GedcomAssertion} assertion */
export function assessGedcomParentageAssertion(assertion) {
  record(assertion, 'GEDCOM assertion');
  const fields = ['profile', 'dataClassification', 'familyId', 'childId', 'familyRolePointers', 'pedigree', 'sourceRefs'];
  if (Object.keys(assertion).some(k => !fields.includes(k)) || fields.some(k => !own(assertion, k))
      || assertion.profile !== 'gedcom7-relationship-assertions-v1' || assertion.dataClassification !== 'synthetic') throw new PedigreeInterchangeError('Supply the exact synthetic GEDCOM assertion profile, not a raw file or clinical record');
  externalId(assertion.familyId, 'gedcom7', 'family ID'); externalId(assertion.childId, 'gedcom7', 'child ID');
  record(assertion.familyRolePointers, 'familyRolePointers');
  if (Object.keys(assertion.familyRolePointers).some(k => !['HUSB', 'WIFE'].includes(k))) throw new PedigreeInterchangeError('Only preserved HUSB/WIFE pointers are admitted');
  for (const id of Object.values(assertion.familyRolePointers)) externalId(id, 'gedcom7', 'role pointer');
  if (!['BIRTH', 'ADOPTED', 'FOSTER', 'SEALING', 'OTHER'].includes(assertion.pedigree) || !Array.isArray(assertion.sourceRefs) || !assertion.sourceRefs.length || assertion.sourceRefs.length > 64
      || assertion.sourceRefs.some(id => typeof id !== 'string' || !id.length || id.length > 256)) throw new PedigreeInterchangeError('A declared pedigree enumeration and source references are required');
  return { profile: assertion.profile, profileRevision: 1, source: structuredClone(assertion), geneticEdges: [], inferredSex: [],
    state: assertion.pedigree === 'BIRTH' ? 'ambiguous' : 'unsupported',
    diagnostics: [diagnostic('AMBIGUOUS_GENEALOGICAL_PARENTAGE', '/pedigree', 'BIRTH establishes neither genetic nor social parentage; other genealogy states are not genetic assertions.'),
      diagnostic('UNINTERPRETED_FAMILY_ROLES', '/familyRolePointers', 'HUSB/WIFE establish neither sex/gender nor genetic parental roles.')],
    sourceLocators: ['https://gedcom.io/specifications/FamilySearchGEDCOMv7.html#enumset-PEDI', 'https://gedcom.io/specifications/FamilySearchGEDCOMv7.html#FAMILY_RECORD'],
    nextAction: 'Retain source and require separate explicit evidence before any canonical genetic assertion.' };
}
