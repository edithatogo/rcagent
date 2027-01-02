import schemaSource from '../schema/pedigree.schema.json' with { type: 'json' };
import { checkPedigreeAdmission } from './admission.mjs';

export const PEDIGREE_CONTRACT_ID = 'clinical-pedigree-contract-v0';
export const PEDIGREE_SCHEMA_VERSION = '0.3.0';
export const PEDIGREE_LEGACY_SCHEMA_VERSION = '0.1.0';

/** @typedef {import('../index.d.ts').PedigreeDocument} PedigreeDocument */
/** @typedef {import('../index.d.ts').PedigreeDiagnostic} Diagnostic */
/** @typedef {import('../index.d.ts').PedigreePerson} Person */
/** @typedef {import('../index.d.ts').PedigreeParentage} Parentage */
/** @typedef {import('../index.d.ts').PedigreeSource} Source */
/** @typedef {boolean | {allOf?: SchemaRule[], if?: SchemaRule, then?: SchemaRule, $ref?: string,
 * type?: string | string[], const?: unknown, enum?: unknown[], minimum?: number, maximum?: number,
 * minLength?: number, maxLength?: number, pattern?: string, items?: SchemaRule,
 * minItems?: number, maxItems?: number, uniqueItems?: boolean, properties?: Record<string, SchemaRule>,
 * required?: string[], additionalProperties?: boolean}} SchemaRule */
/** @type {Exclude<SchemaRule, boolean> & {$defs: Record<string, SchemaRule>}} */
const schema = schemaSource;

/** @param {object} object @param {PropertyKey} key */
const own = (object, key) => Object.hasOwn(object, key);
/** @param {string} path @param {string | number} key */
const pointer = (path, key) => `${path}/${String(key).replaceAll('~', '~0').replaceAll('/', '~1')}`;
/** @param {Diagnostic[]} diagnostics @param {string} code @param {string} path @param {string} message */
const add = (diagnostics, code, path, message) => diagnostics.push({ code, path, message });

/** @param {unknown} value @returns {value is Record<string, unknown>} */
function isRecord(value) {
  if (value === null || typeof value !== 'object' || Array.isArray(value)) return false;
  const prototype = Object.getPrototypeOf(value);
  return prototype === Object.prototype || prototype === null;
}

/** @param {unknown} value @param {string} type */
function hasType(value, type) {
  if (type === 'null') return value === null;
  if (type === 'array') return Array.isArray(value);
  if (type === 'integer') return Number.isSafeInteger(value);
  if (type === 'number') return typeof value === 'number' && Number.isFinite(value);
  if (type === 'object') return isRecord(value);
  return typeof value === type;
}

// This checks the fixed schema's small structural vocabulary. It is not a
// general JSON Schema implementation and never resolves remote references.
/** @param {unknown} value @param {SchemaRule} rule @param {string} path @param {Diagnostic[]} diagnostics */
function checkStructure(value, rule, path, diagnostics) {
  if (rule === true) return;
  if (rule === false) {
    add(diagnostics, 'UNSUPPORTED_IN_VERSION', path, 'This field is unsupported by the selected schema version.');
    return;
  }
  for (const child of rule.allOf ?? []) checkStructure(value, child, path, diagnostics);
  if (rule.if) {
    /** @type {Diagnostic[]} */
    const condition = [];
    checkStructure(value, rule.if, path, condition);
    if (!condition.length && rule.then !== undefined) checkStructure(value, rule.then, path, diagnostics);
  }
  if (rule.$ref) {
    const definition = schema.$defs[rule.$ref.slice('#/$defs/'.length)];
    if (definition === undefined) throw new Error('Unknown local pedigree schema definition.');
    checkStructure(value, definition, path, diagnostics);
    return;
  }
  if (rule.type) {
    const types = Array.isArray(rule.type) ? rule.type : [rule.type];
    if (!types.some((type) => hasType(value, type))) {
      add(diagnostics, 'INVALID_TYPE', path, `Expected ${types.join(' or ')}.`);
      return;
    }
  }
  if (own(rule, 'const') && value !== rule.const) {
    add(diagnostics, 'INVALID_CONSTANT', path, 'The value is outside this versioned contract.');
  }
  if (rule.enum && !rule.enum.includes(value)) {
    add(diagnostics, 'INVALID_ENUM', path, 'The value is outside the declared vocabulary.');
  }
  if (typeof value === 'number' && ((rule.minimum !== undefined && value < rule.minimum)
    || (rule.maximum !== undefined && value > rule.maximum))) {
    add(diagnostics, 'NUMBER_BOUNDS', path, 'The number is outside its declared bounds.');
  }
  if (typeof value === 'string') {
    const characters = Array.from(value);
    if (characters.some((character) => {
      const code = character.codePointAt(0) ?? 0;
      return (code < 32 && ![9, 10, 13].includes(code)) || (code >= 0xd800 && code <= 0xdfff) || code === 0xfffe || code === 0xffff;
    })) add(diagnostics, 'INVALID_TEXT_CHARACTER', path, 'Text must contain characters supported by XML 1.0 SVG.');
    const length = characters.length;
    if ((rule.minLength !== undefined && length < rule.minLength)
      || (rule.maxLength !== undefined && length > rule.maxLength)) {
      add(diagnostics, 'INVALID_LENGTH', path, 'The string is outside its declared length bounds.');
    }
    if (rule.pattern && !new RegExp(rule.pattern, 'u').test(value)) {
      add(diagnostics, 'INVALID_IDENTIFIER', path, 'Use a letter followed by letters, digits, underscores or hyphens.');
    }
  }
  if (Array.isArray(value) && rule.items) {
    if ((rule.minItems !== undefined && value.length < rule.minItems)
      || (rule.maxItems !== undefined && value.length > rule.maxItems)) {
      add(diagnostics, 'ARRAY_SIZE', path, 'The array is outside its declared size bounds.');
      return;
    }
    const seen = new Set(/** @type {unknown[]} */ ([]));
    for (let index = 0; index < value.length; index += 1) {
      const itemPath = pointer(path, index);
      checkStructure(value[index], rule.items, itemPath, diagnostics);
      // uniqueItems is used only for identifier arrays in this fixed schema.
      if (rule.uniqueItems && seen.has(value[index])) {
        add(diagnostics, 'DUPLICATE_ITEM', itemPath, 'Identifier arrays cannot repeat a value.');
      }
      seen.add(value[index]);
    }
  }
  if (isRecord(value) && rule.properties) {
    for (const name of rule.required ?? []) {
      if (!own(value, name)) add(diagnostics, 'REQUIRED_FIELD', pointer(path, name), 'This field is required.');
    }
    for (const name of Object.keys(value).sort()) {
      if (!own(rule.properties, name)) {
        if (rule.additionalProperties === false) add(diagnostics, 'UNKNOWN_FIELD', pointer(path, name), 'This field is not supported by the pedigree contract.');
      } else {
        const childPath = pointer(path, name);
        if (!diagnostics.some(diagnostic => diagnostic.code === 'UNSUPPORTED_IN_VERSION' && diagnostic.path === childPath)) {
          const property = rule.properties[name];
          if (property !== undefined) checkStructure(value[name], property, childPath, diagnostics);
        }
      }
    }
  }
}

/** @param {Diagnostic[]} diagnostics */
function finish(diagnostics) {
  diagnostics.sort((left, right) => {
    if (left.path !== right.path) return left.path < right.path ? -1 : 1;
    if (left.code !== right.code) return left.code < right.code ? -1 : 1;
    return 0;
  });
  return Object.freeze({
    valid: diagnostics.length === 0,
    diagnostics: Object.freeze(diagnostics.map((diagnostic) => Object.freeze(diagnostic))),
  });
}

/** @typedef {PedigreeDocument | Source | Person | Parentage | import('../index.d.ts').PedigreeUnion
 * | import('../index.d.ts').PedigreeCondition | import('../index.d.ts').PedigreeMultipleBirth
 * | import('../index.d.ts').PedigreeReproductiveEvent | import('../index.d.ts').PedigreeParentageHypothesis
 * | import('../index.d.ts').PedigreeFinding | import('../index.d.ts').PedigreeMolecularResult
 * | import('../index.d.ts').PedigreeRelationshipEpisode} Entity */
/** @param {PedigreeDocument} document */
function recordsOf(document) {
  /** @type {{record: Entity, path: string, kind: string}[]} */
  const records = [{ record: document, path: '', kind: 'pedigree' }];
  for (const name of /** @type {const} */ (['sources', 'persons', 'unions', 'parentages', 'conditions', 'multipleBirths', 'reproductiveEvents', 'parentageHypotheses'])) {
    (document[name] ?? []).forEach((record, index) => {
      const path = `/${name}/${index}`;
      records.push({ record, path, kind: name });
      if ('displaySymbol' in record) {
        // In this closed, structurally checked schema only persons have this field.
        const person = /** @type {Person} */ (record);
        for (const kind of /** @type {const} */ (['findings', 'molecularResults'])) {
          (person[kind] ?? []).forEach((item, itemIndex) => {
            records.push({ record: item, path: `${path}/${kind}/${itemIndex}`, kind });
          });
        }
      }
      if ('memberIds' in record && 'certainty' in record) {
        (record.episodes ?? []).forEach((item, itemIndex) => {
          records.push({ record: item, path: `${path}/episodes/${itemIndex}`, kind: 'episodes' });
        });
      }
    });
  }
  return records;
}

/** @param {{sourceRefs: string[]}} record @param {string} path @param {ReadonlyMap<string, Source>} sources @param {Diagnostic[]} diagnostics */
function checkSources(record, path, sources, diagnostics) {
  record.sourceRefs.forEach((id, index) => {
    if (!sources.has(id)) add(diagnostics, 'UNKNOWN_SOURCE', `${path}/sourceRefs/${index}`, 'Reference a declared source.');
  });
}

/** @param {{sourceRefs: string[], status: string, value?: unknown}} record @param {string} path @param {ReadonlyMap<string, Source>} sources @param {Diagnostic[]} diagnostics */
function checkObservation(record, path, sources, diagnostics) {
  checkSources(record, path, sources, diagnostics);
  if (record.status === 'reported' && !own(record, 'value')) {
    add(diagnostics, 'REPORTED_VALUE_REQUIRED', `${path}/value`, 'A reported observation requires its supplied value.');
  } else if (record.status !== 'reported' && own(record, 'value')) {
    add(diagnostics, 'UNEXPECTED_OBSERVATION_VALUE', `${path}/value`, 'Unknown or not-recorded observations cannot contain an asserted value.');
  }
}

/** @param {ReadonlyMap<string, unknown>} persons @param {readonly {parentId: string | null, childId: string}[]} parentages */
function hasDirectedCycle(persons, parentages) {
  const children = new Map([...persons.keys()].map((id) => [id, new Set(/** @type {string[]} */ ([]))]));
  const incoming = new Map([...persons.keys()].map((id) => [id, 0]));
  for (const { parentId, childId } of parentages) {
    if (parentId === null) continue;
    const descendants = children.get(parentId);
    if (!descendants) throw new Error('Parent reference was not structurally checked.');
    if (descendants.has(childId)) continue;
    descendants.add(childId);
    incoming.set(childId, (incoming.get(childId) ?? 0) + 1);
  }
  const queue = [...persons.keys()].filter((id) => incoming.get(id) === 0);
  for (let index = 0; index < queue.length; index += 1) {
    const id = queue[index];
    if (id === undefined) throw new Error('Missing pedigree cycle queue entry.');
    for (const childId of children.get(id) ?? []) {
      incoming.set(childId, (incoming.get(childId) ?? 0) - 1);
      if (incoming.get(childId) === 0) queue.push(childId);
    }
  }
  return queue.length !== persons.size;
}

/** @param {import('../index.d.ts').PedigreeDateObservation} record @param {string} path @param {ReadonlyMap<string, Source>} sources @param {Diagnostic[]} diagnostics */
function checkDate(record, path, sources, diagnostics) {
  checkObservation(record, path, sources, diagnostics);
  if (record.status !== 'reported') {
    if (own(record, 'qualifier')) add(diagnostics, 'UNEXPECTED_OBSERVATION_VALUE', `${path}/qualifier`, 'An unknown or not-recorded date has no asserted qualifier.');
    return null;
  }
  if (record.value === undefined) return null;
  const match = /^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$/u.exec(record.value);
  const year = Number(match?.[1]); const month = match?.[2] === undefined ? null : Number(match[2]);
  const day = match?.[3] === undefined ? null : Number(match[3]);
  /** @param {number} candidate */
  const lastDay = candidate => [31, year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0) ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][candidate - 1] ?? 0;
  if (!match || year < 1 || (month !== null && (month < 1 || month > 12)) || (day !== null && (day < 1 || month === null || day > lastDay(month)))) {
    add(diagnostics, 'INVALID_DATE', `${path}/value`, 'Supply a real Gregorian date as YYYY, YYYY-MM or YYYY-MM-DD, preserving its known precision.');
    return null;
  }
  if (record.qualifier && record.qualifier !== 'exact') return null;
  return { first: year * 10000 + (month ?? 1) * 100 + (day ?? 1), last: year * 10000 + (month ?? 12) * 100 + (day ?? lastDay(month ?? 12)) };
}

/** @param {import('../index.d.ts').PedigreeAgeObservation} record @param {string} path @param {ReadonlyMap<string, Source>} sources @param {Diagnostic[]} diagnostics */
function checkAge(record, path, sources, diagnostics) {
  checkObservation(record, path, sources, diagnostics);
  if (record.status === 'reported' && !own(record, 'unit')) {
    add(diagnostics, 'REQUIRED_AGE_UNIT', `${path}/unit`, 'A supplied age requires an explicit unit.');
  }
  if (record.status !== 'reported') {
    for (const field of ['unit', 'qualifier']) if (own(record, field)) {
      add(diagnostics, 'UNEXPECTED_OBSERVATION_VALUE', `${path}/${field}`, 'An unknown or not-recorded age cannot assert a unit or qualifier.');
    }
  }
  if (record.asOf) checkDate(record.asOf, `${path}/asOf`, sources, diagnostics);
}

/** @param {{first: number, last: number} | null} start @param {{first: number, last: number} | null} end @param {string} path @param {Diagnostic[]} diagnostics */
function checkOrder(start, end, path, diagnostics) {
  if (start && end && start.first > end.last) {
    add(diagnostics, 'DATE_ORDER_CONFLICT', path, 'The supplied exact date intervals make the ending precede the beginning.');
  }
}

/** @param {PedigreeDocument} document @param {ReadonlyMap<string, Person>} persons @param {Diagnostic[]} diagnostics */
function checkMultipleBirths(document, persons, diagnostics) {
  const memberships = new Set(/** @type {string[]} */ ([]));
  (document.multipleBirths ?? []).forEach((group, index) => {
    const path = `/multipleBirths/${index}`;
    group.memberIds.forEach((id, memberIndex) => {
      if (!persons.has(id)) add(diagnostics, 'UNKNOWN_PERSON', `${path}/memberIds/${memberIndex}`, 'A multiple-birth member must reference a declared individual.');
      else if (persons.get(id)?.groupCount) add(diagnostics, 'AGGREGATE_IDENTITY_ROLE', `${path}/memberIds/${memberIndex}`, 'An aggregate sibling glyph cannot stand for an identified multiple-birth member.');
      if (memberships.has(id)) add(diagnostics, 'DUPLICATE_MULTIPLE_BIRTH_MEMBERSHIP', `${path}/memberIds/${memberIndex}`, 'An individual cannot belong to two declared multiple-birth events.');
      memberships.add(id);
    });
    const subgroups = group.monozygoticSubgroups ?? [];
    if ((group.zygosity === 'dizygotic' && group.memberIds.length !== 2)
      || (group.zygosity === 'trizygotic' && group.memberIds.length !== 3)
      || (group.zygosity === 'polyzygotic' && group.memberIds.length < 3)
      || (group.zygosity === 'mixed' && (!subgroups.length || group.memberIds.length < 3))
      || (group.zygosity !== 'mixed' && subgroups.length)) {
      add(diagnostics, 'INVALID_MULTIPLE_BIRTH_GROUP', path, 'Dizygotic identifies two, trizygotic three and polyzygotic at least three members; only mixed groups declare proper monozygotic subgroups.');
    }
    const used = new Set(/** @type {string[]} */ ([]));
    subgroups.forEach((ids, subgroupIndex) => {
      if (ids.length === group.memberIds.length || ids.some(id => !group.memberIds.includes(id) || used.has(id))) {
        add(diagnostics, 'INVALID_MONOZYGOTIC_SUBGROUP', `${path}/monozygoticSubgroups/${subgroupIndex}`, 'Each monozygotic subgroup must be a proper, disjoint subset of the declared multiple-birth members.');
      }
      for (const id of ids) used.add(id);
    });
  });
}

/** @param {PedigreeDocument} document @param {ReadonlyMap<string, Person>} persons @param {Parentage[]} relations @param {string} path @param {Diagnostic[]} diagnostics @param {boolean} legacy */
function checkScenario(document, persons, relations, path, diagnostics, legacy) {
  const edges = new Set(/** @type {string[]} */ ([]));
  /** @type {Map<string, number>} */
  const counts = new Map();
  for (const relation of relations) {
    const index = document.parentages.indexOf(relation);
    const count = (counts.get(relation.childId) ?? 0) + 1; counts.set(relation.childId, count);
    if (legacy && count > 2) add(diagnostics, 'UNSUPPORTED_PARENTAGE_ARITY', `/parentages/${index}`, 'This legacy contract supports at most two declared genetic-parent slots per child.');
    if (relation.parentId !== null) {
      const edge = `${relation.kind}\u0000${relation.parentId}\u0000${relation.childId}`;
      if (edges.has(edge)) add(diagnostics, 'DUPLICATE_PARENTAGE', `/parentages/${index}`, 'Do not repeat the same typed directed parentage within one scenario.');
      edges.add(edge);
    }
    if (relation.kind === 'gestational' && relation.gestationalRole) {
      const genetic = relation.parentId !== null && relations.some(candidate => candidate.kind === 'genetic'
        && candidate.parentId === relation.parentId && candidate.childId === relation.childId);
      if (relation.gestationalRole === 'carrier' && genetic) {
        add(diagnostics, 'GESTATIONAL_ROLE_CONFLICT', `/parentages/${index}/gestationalRole`, 'An explicitly non-genetic gestational carrier cannot also have a genetic relationship to the same child in this scenario.');
      }
      if (relation.gestationalRole === 'genetic-and-gestational' && !genetic) {
        add(diagnostics, 'REQUIRED_GENETIC_PARENTAGE', `/parentages/${index}/gestationalRole`, 'A dual genetic and gestational role requires a separate, identified genetic relationship in the same scenario.');
      }
    }
  }
  /** @type {Map<string, Set<number>>} */
  const ranks = new Map();
  document.persons.forEach((person, index) => {
    if (person.birthOrder === undefined) return;
    for (const kind of ['genetic', 'adoptive']) {
      const parents = relations.filter(edge => edge.kind === kind && edge.childId === person.id);
      if (parents.length < (kind === 'genetic' ? 2 : 1) || parents.some(edge => edge.parentId === null)) continue;
      if (kind === 'adoptive' && parents.some(edge => edge.certainty !== 'reported' || edge.hypothesisId)) continue;
      const family = `${kind}\u0000${parents.map(edge => edge.parentId).sort().join('\u0000')}`;
      const familyRanks = ranks.get(family) ?? new Set(/** @type {number[]} */ ([]));
      ranks.set(family, familyRanks);
      if (familyRanks.has(person.birthOrder)) {
        add(diagnostics, 'DUPLICATE_BIRTH_ORDER', `/persons/${index}/birthOrder`, 'Members of the same complete explicit parent group cannot share a supplied birth-order rank.');
      }
      familyRanks.add(person.birthOrder);
    }
  });
  if (hasDirectedCycle(persons, relations)) {
    add(diagnostics, 'DIRECTED_PARENTAGE_CYCLE', path, 'One declared parentage scenario must not make an individual their own ancestor.');
  } else if (document.multipleBirths?.length) {
    const components = new Map([...persons.keys()].map(id => [id, id]));
    for (const group of document.multipleBirths) for (const id of group.memberIds) components.set(id, group.id);
    const nodes = new Map([...components.values()].map(id => [id, null]));
    const edges = relations.filter(relation => relation.parentId !== null).map(relation => ({
      parentId: relation.parentId === null ? null : components.get(relation.parentId) ?? relation.parentId,
      childId: components.get(relation.childId) ?? relation.childId,
    }));
    if (hasDirectedCycle(nodes, edges)) {
      add(diagnostics, 'INCOMPATIBLE_MULTIPLE_BIRTH_GENERATION', path === '/parentages' ? '/multipleBirths' : path,
        'This parentage scenario cannot place every declared multiple-birth group in one generation.');
    }
  }
}

/**
 * Validate a JSON-decoded pedigree without mutation.
 * Success establishes the selected structural/domain contract only. The
 * validator does not infer symbols, parent roles, findings, kinship or risk.
 * This module performs domain validation only; parsing and rendering have their
 * own modules. Clinical admission additionally requires the supplied host
 * policy; validation does not establish clinical or full notation conformance.
 * @param {unknown} input
 * @param {import('../index.d.ts').PedigreeInputOptions} [options]
 */
export function validatePedigree(input, options = {}) {
  /** @type {Diagnostic[]} */
  const diagnostics = [];
  checkStructure(input, schema, '', diagnostics);
  if (diagnostics.length) return finish(diagnostics);
  // The fixed closed schema has checked all shapes and declared vocabularies.
  const document = /** @type {PedigreeDocument} */ (input);

  const records = recordsOf(document);
  const ids = new Set(/** @type {string[]} */ ([]));
  for (const { record, path } of records) {
    if (ids.has(record.id)) add(diagnostics, 'DUPLICATE_ID', `${path}/id`, 'Every entity needs a globally unique ID.');
    ids.add(record.id);
  }
  if (diagnostics.length) return finish(diagnostics);

  const sources = new Map(document.sources.map((record) => [record.id, record]));
  const persons = new Map(document.persons.map((record) => [record.id, record]));
  const unions = new Map(document.unions.map((record) => [record.id, record]));
  const conditions = new Map((document.conditions ?? []).map(record => [record.id, record]));
  const hypotheses = new Map((document.parentageHypotheses ?? []).map(record => [record.id, record]));
  const parentages = new Map(document.parentages.map(record => [record.id, record]));
  document.sources.forEach((source, index) => {
    if (source.kind !== (document.dataClassification === 'clinical' ? 'supplied-record' : 'synthetic-fixture')) {
      add(diagnostics, 'SOURCE_CLASSIFICATION_MISMATCH', `/sources/${index}/kind`, 'Source kind must match the explicitly declared document classification.');
    }
  });
  for (const { record, path, kind } of records) {
    if (kind !== 'pedigree' && kind !== 'sources' && 'sourceRefs' in record) checkSources(record, path, sources, diagnostics);
    if ('conditionId' in record && record.conditionId && !conditions.has(record.conditionId)) {
      add(diagnostics, 'UNKNOWN_CONDITION', `${path}/conditionId`, 'Reference a declared condition identity.');
    }
  }
  if (document.probandId !== undefined && !persons.has(document.probandId)) {
    add(diagnostics, 'UNKNOWN_PERSON', '/probandId', 'The proband must reference a declared person.');
  }
  if (document.consultandId !== undefined && !persons.has(document.consultandId)) {
    add(diagnostics, 'UNKNOWN_PERSON', '/consultandId', 'The consultand must reference a declared person.');
  }
  for (const role of /** @type {const} */ (['probandId', 'consultandId'])) {
    const id = document[role];
    if (id !== undefined && persons.get(id)?.groupCount) add(diagnostics, 'AGGREGATE_IDENTITY_ROLE', `/${role}`, 'An aggregate sibling glyph is not an individual proband or consultand.');
  }
  if (own(document, 'shadingFinding') && own(document, 'shadingConditions')) {
    add(diagnostics, 'SHADING_SELECTION_CONFLICT', '/shadingConditions', 'Select either one legacy finding label or explicit condition identities, not both.');
  }
  (document.shadingConditions ?? []).forEach((id, index) => {
    if (!conditions.has(id)) add(diagnostics, 'UNKNOWN_CONDITION', `/shadingConditions/${index}`, 'Select a declared condition identity.');
  });
  document.persons.forEach((person, index) => {
    const path = `/persons/${index}`;
    if (own(document, 'shadingFinding') && (person.findings ?? []).filter((finding) => finding.label === document.shadingFinding).length > 1) {
      add(diagnostics, 'AMBIGUOUS_SHADING_FINDING', `/persons/${index}/findings`, 'A person cannot have multiple findings matching the selected shading label.');
    }
    const seenConditions = new Set(/** @type {string[]} */ ([]));
    for (const finding of person.findings ?? []) {
      if (person.groupCount && (finding.status === 'present' || ['symptomatic', 'presymptomatic'].includes(finding.clinicalStatus ?? ''))) {
        add(diagnostics, 'AGGREGATE_FINDING_STATE', `${path}/findings`, 'Use separate individual records for supplied affected or symptomatic condition states rather than an aggregate sibling count.');
      }
      if (!finding.conditionId) continue;
      if (seenConditions.has(finding.conditionId)) add(diagnostics, 'AMBIGUOUS_CONDITION_FINDING', `${path}/findings`, 'Do not silently resolve multiple supplied states for the same condition.');
      seenConditions.add(finding.conditionId);
    }
    for (const name of /** @type {const} */ (['gender', 'sexAssignedAtBirth'])) {
      const observation = person[name];
      if (observation !== undefined) checkObservation(observation, `${path}/${name}`, sources, diagnostics);
    }
    for (const name of /** @type {const} */ (['adoption', 'evaluated', 'groupCount', 'reproductiveStatus'])) {
      const observation = person[name];
      if (observation) checkSources(observation, `${path}/${name}`, sources, diagnostics);
    }
    const birth = person.birthDate ? checkDate(person.birthDate, `${path}/birthDate`, sources, diagnostics) : null;
    const death = person.deathDate ? checkDate(person.deathDate, `${path}/deathDate`, sources, diagnostics) : null;
    checkOrder(birth, death, `${path}/deathDate`, diagnostics);
    if (person.age) checkAge(person.age, `${path}/age`, sources, diagnostics);
    if (person.reproductiveOutcome) {
      const outcome = person.reproductiveOutcome;
      checkSources(outcome, `${path}/reproductiveOutcome`, sources, diagnostics);
      if (outcome.gestationalAge) checkAge(outcome.gestationalAge, `${path}/reproductiveOutcome/gestationalAge`, sources, diagnostics);
      if (outcome.date) checkDate(outcome.date, `${path}/reproductiveOutcome/date`, sources, diagnostics);
      if (person.lifeStatus === 'alive' && ['stillbirth', 'spontaneous-loss', 'termination'].includes(outcome.status)) {
        add(diagnostics, 'PREGNANCY_LIFE_STATUS_CONFLICT', `${path}/lifeStatus`, 'A terminal pregnancy outcome cannot simultaneously describe the depicted individual as alive.');
      }
    }
    (person.molecularResults ?? []).forEach((record, resultIndex) => {
      if (record.status === 'reported') return;
      for (const name of ['variant', 'zygosity', 'interpretation']) if (own(record, name)) {
        add(diagnostics, 'UNEXPECTED_OBSERVATION_VALUE', `${path}/molecularResults/${resultIndex}/${name}`, 'An unknown or not-recorded molecular result cannot assert a result value.');
      }
    });
  });
  document.unions.forEach((union, index) => {
    const path = `/unions/${index}`;
    union.memberIds.forEach((id, memberIndex) => {
      if (!persons.has(id)) add(diagnostics, 'UNKNOWN_PERSON', `/unions/${index}/memberIds/${memberIndex}`, 'A union member must reference a declared person.');
      else if (persons.get(id)?.groupCount) add(diagnostics, 'AGGREGATE_IDENTITY_ROLE', `${path}/memberIds/${memberIndex}`, 'An aggregate sibling glyph cannot stand for an individual partner.');
    });
    if (union.consanguinity !== undefined) checkSources(union.consanguinity, `/unions/${index}/consanguinity`, sources, diagnostics);
    if (union.reproductiveStatus) checkSources(union.reproductiveStatus, `${path}/reproductiveStatus`, sources, diagnostics);
    if (union.termination) {
      checkSources(union.termination, `${path}/termination`, sources, diagnostics);
      if (union.termination.date) checkDate(union.termination.date, `${path}/termination/date`, sources, diagnostics);
    }
    (union.episodes ?? []).forEach((episode, episodeIndex) => {
      const episodePath = `${path}/episodes/${episodeIndex}`;
      const start = episode.start ? checkDate(episode.start, `${episodePath}/start`, sources, diagnostics) : null;
      const end = episode.end ? checkDate(episode.end, `${episodePath}/end`, sources, diagnostics) : null;
      checkOrder(start, end, `${episodePath}/end`, diagnostics);
    });
  });

  document.parentages.forEach((parentage, index) => {
    const path = `/parentages/${index}`;
    const { parentId, childId, certainty } = parentage;
    if (!persons.has(childId)) add(diagnostics, 'UNKNOWN_PERSON', `${path}/childId`, 'A child must reference a declared person.');
    if (parentage.hypothesisId && !hypotheses.has(parentage.hypothesisId)) {
      add(diagnostics, 'UNKNOWN_HYPOTHESIS', `${path}/hypothesisId`, 'Reference an explicitly declared alternative parentage scenario.');
    }
    if (parentage.kind !== 'genetic') {
      for (const name of ['contribution', 'donor', 'role']) if (own(parentage, name)) {
        add(diagnostics, 'PARENTAGE_ROLE_MISMATCH', `${path}/${name}`, 'Gamete contribution, donor and genetic parental-role declarations belong to an explicit genetic relationship.');
      }
    }
    if (parentage.kind !== 'gestational' && own(parentage, 'gestationalRole')) {
      add(diagnostics, 'PARENTAGE_ROLE_MISMATCH', `${path}/gestationalRole`, 'A gestational-role declaration belongs to an explicit gestational relationship.');
    }

    if (parentId === null) {
      if (certainty !== 'unknown') add(diagnostics, 'UNKNOWN_PARENT_CERTAINTY', `${path}/certainty`, 'An unidentified parent requires certainty unknown.');
      if (own(parentage, 'unionId')) add(diagnostics, 'UNKNOWN_PARENT_UNION', `${path}/unionId`, 'An unidentified parent cannot imply membership of a declared union.');
    } else {
      if (!persons.has(parentId)) add(diagnostics, 'UNKNOWN_PERSON', `${path}/parentId`, 'A parent must reference a declared person.');
      else if (persons.get(parentId)?.groupCount) add(diagnostics, 'AGGREGATE_IDENTITY_ROLE', `${path}/parentId`, 'An aggregate sibling glyph cannot stand for an individual parent.');
      if (certainty === 'unknown') add(diagnostics, 'IDENTIFIED_PARENT_CERTAINTY', `${path}/certainty`, 'Use reported or uncertain for an identified candidate parent.');
      if (parentId === childId) add(diagnostics, 'SELF_PARENTAGE', path, 'An individual cannot be their own parent.');
    }
    if (parentage.unionId !== undefined) {
      const union = unions.get(parentage.unionId);
      if (!union) {
        add(diagnostics, 'UNKNOWN_UNION', `${path}/unionId`, 'Reference a declared union.');
      } else {
        if (parentId !== null && !union.memberIds.includes(parentId)) add(diagnostics, 'UNION_PARENT_MISMATCH', `${path}/parentId`, 'The specified parent is not a member of the referenced union.');
        if (union.memberIds.includes(childId)) add(diagnostics, 'UNION_CHILD_MEMBER', `${path}/childId`, 'A child attributed to a union cannot be a member of that union.');
      }
    }
  });
  checkMultipleBirths(document, persons, diagnostics);
  (document.reproductiveEvents ?? []).forEach((event, index) => {
    const path = `/reproductiveEvents/${index}`;
    event.childIds.forEach((id, childIndex) => {
      if (!persons.has(id)) add(diagnostics, 'UNKNOWN_PERSON', `${path}/childIds/${childIndex}`, 'An ART event must reference an explicitly depicted child or pregnancy identity.');
    });
    (event.parentageIds ?? []).forEach((id, edgeIndex) => {
      const relation = parentages.get(id);
      if (!relation) add(diagnostics, 'UNKNOWN_PARENTAGE', `${path}/parentageIds/${edgeIndex}`, 'Reference a declared parentage record; ART does not create one.');
      else if (!event.childIds.includes(relation.childId)) add(diagnostics, 'REPRODUCTIVE_EVENT_CHILD_MISMATCH', `${path}/parentageIds/${edgeIndex}`, 'A referenced parentage record must belong to one of the event\'s declared children.');
    });
  });
  if (diagnostics.length) return finish(diagnostics);
  const base = document.parentages.filter(relation => !relation.hypothesisId);
  checkScenario(document, persons, base, '/parentages', diagnostics, document.schemaVersion !== '0.3.0');
  if (diagnostics.length) return finish(diagnostics);
  (document.parentageHypotheses ?? []).forEach((hypothesis, index) => {
    checkScenario(document, persons, [...base, ...document.parentages.filter(relation => relation.hypothesisId === hypothesis.id)], `/parentageHypotheses/${index}`, diagnostics, false);
  });
  if (!diagnostics.length) diagnostics.push(...checkPedigreeAdmission(document, options?.admission, options?.operation ?? 'validate'));
  return finish(diagnostics);
}
