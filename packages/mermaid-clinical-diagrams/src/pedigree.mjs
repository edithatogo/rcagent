import schema from '../schema/pedigree.schema.json' with { type: 'json' };

export const PEDIGREE_CONTRACT_ID = 'clinical-pedigree-contract-v0';
export const PEDIGREE_SCHEMA_VERSION = '0.1.0';

const own = (object, key) => Object.hasOwn(object, key);
const pointer = (path, key) => `${path}/${String(key).replaceAll('~', '~0').replaceAll('/', '~1')}`;
const add = (diagnostics, code, path, message) => diagnostics.push({ code, path, message });

function hasType(value, type) {
  if (type === 'null') return value === null;
  if (type === 'array') return Array.isArray(value);
  if (type === 'object') {
    if (value === null || typeof value !== 'object' || Array.isArray(value)) return false;
    const prototype = Object.getPrototypeOf(value);
    return prototype === Object.prototype || prototype === null;
  }
  return typeof value === type;
}

// This checks the fixed schema's small structural vocabulary. It is not a
// general JSON Schema implementation and never resolves remote references.
function checkStructure(value, rule, path, diagnostics) {
  if (rule.$ref) {
    checkStructure(value, schema.$defs[rule.$ref.slice('#/$defs/'.length)], path, diagnostics);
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
  if (typeof value === 'string') {
    const length = Array.from(value).length;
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
    const seen = new Set();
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
  if (hasType(value, 'object') && rule.properties) {
    for (const name of rule.required ?? []) {
      if (!own(value, name)) add(diagnostics, 'REQUIRED_FIELD', pointer(path, name), 'This field is required.');
    }
    for (const name of Object.keys(value).sort()) {
      if (!own(rule.properties, name)) {
        add(diagnostics, 'UNKNOWN_FIELD', pointer(path, name), 'This field is not supported by version 0.1.0.');
      } else {
        checkStructure(value[name], rule.properties[name], pointer(path, name), diagnostics);
      }
    }
  }
}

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

function recordsOf(document) {
  const records = [{ record: document, path: '', kind: 'pedigree' }];
  for (const name of ['sources', 'persons', 'unions', 'parentages']) {
    document[name].forEach((record, index) => {
      const path = `/${name}/${index}`;
      records.push({ record, path, kind: name });
      if (name === 'persons') {
        (record.findings ?? []).forEach((finding, findingIndex) => {
          records.push({ record: finding, path: `${path}/findings/${findingIndex}`, kind: 'findings' });
        });
      }
    });
  }
  return records;
}

function checkSources(record, path, sources, diagnostics) {
  record.sourceRefs.forEach((id, index) => {
    if (!sources.has(id)) add(diagnostics, 'UNKNOWN_SOURCE', `${path}/sourceRefs/${index}`, 'Reference a declared source.');
  });
}

function checkObservation(record, path, sources, diagnostics) {
  checkSources(record, path, sources, diagnostics);
  if (record.status === 'reported' && !own(record, 'value')) {
    add(diagnostics, 'REPORTED_VALUE_REQUIRED', `${path}/value`, 'A reported observation requires its supplied value.');
  } else if (record.status !== 'reported' && own(record, 'value')) {
    add(diagnostics, 'UNEXPECTED_OBSERVATION_VALUE', `${path}/value`, 'Unknown or not-recorded observations cannot contain an asserted value.');
  }
}

function hasDirectedCycle(persons, parentages) {
  const children = new Map([...persons.keys()].map((id) => [id, new Set()]));
  const incoming = new Map([...persons.keys()].map((id) => [id, 0]));
  for (const { parentId, childId } of parentages) {
    if (parentId === null || children.get(parentId).has(childId)) continue;
    children.get(parentId).add(childId);
    incoming.set(childId, incoming.get(childId) + 1);
  }
  const queue = [...persons.keys()].filter((id) => incoming.get(id) === 0);
  for (let index = 0; index < queue.length; index += 1) {
    for (const childId of children.get(queue[index])) {
      incoming.set(childId, incoming.get(childId) - 1);
      if (incoming.get(childId) === 0) queue.push(childId);
    }
  }
  return queue.length !== persons.size;
}

/**
 * Validate a JSON-decoded, synthetic-declared v0 pedigree without mutation.
 * Success establishes this bounded structural/domain contract only. The
 * validator does not infer symbols, parent roles, findings, kinship or risk.
 * No renderer, Mermaid grammar/registration, clinical-data admission or
 * professional-standard conformance is supplied by this module.
 */
export function validatePedigree(document) {
  const diagnostics = [];
  checkStructure(document, schema, '', diagnostics);
  if (diagnostics.length) return finish(diagnostics);

  const records = recordsOf(document);
  const ids = new Set();
  for (const { record, path } of records) {
    if (ids.has(record.id)) add(diagnostics, 'DUPLICATE_ID', `${path}/id`, 'Every entity needs a globally unique ID.');
    ids.add(record.id);
  }
  if (diagnostics.length) return finish(diagnostics);

  const sources = new Map(document.sources.map((record) => [record.id, record]));
  const persons = new Map(document.persons.map((record) => [record.id, record]));
  const unions = new Map(document.unions.map((record) => [record.id, record]));
  for (const { record, path, kind } of records) {
    if (kind !== 'pedigree' && kind !== 'sources') checkSources(record, path, sources, diagnostics);
  }
  if (own(document, 'probandId') && !persons.has(document.probandId)) {
    add(diagnostics, 'UNKNOWN_PERSON', '/probandId', 'The proband must reference a declared person.');
  }
  document.persons.forEach((person, index) => {
    for (const name of ['gender', 'sexAssignedAtBirth']) {
      if (own(person, name)) checkObservation(person[name], `/persons/${index}/${name}`, sources, diagnostics);
    }
  });
  document.unions.forEach((union, index) => {
    union.memberIds.forEach((id, memberIndex) => {
      if (!persons.has(id)) add(diagnostics, 'UNKNOWN_PERSON', `/unions/${index}/memberIds/${memberIndex}`, 'A union member must reference a declared person.');
    });
    if (own(union, 'consanguinity')) checkSources(union.consanguinity, `/unions/${index}/consanguinity`, sources, diagnostics);
  });

  const counts = new Map();
  const edges = new Set();
  document.parentages.forEach((parentage, index) => {
    const path = `/parentages/${index}`;
    const { parentId, childId, certainty } = parentage;
    const count = (counts.get(childId) ?? 0) + 1;
    counts.set(childId, count);
    if (count > 2) add(diagnostics, 'UNSUPPORTED_PARENTAGE_ARITY', path, 'Version 0.1.0 supports at most two declared genetic-parent slots per child.');
    if (!persons.has(childId)) add(diagnostics, 'UNKNOWN_PERSON', `${path}/childId`, 'A child must reference a declared person.');

    if (parentId === null) {
      if (certainty !== 'unknown') add(diagnostics, 'UNKNOWN_PARENT_CERTAINTY', `${path}/certainty`, 'An unidentified parent requires certainty unknown.');
      if (own(parentage, 'unionId')) add(diagnostics, 'UNKNOWN_PARENT_UNION', `${path}/unionId`, 'An unidentified parent cannot imply membership of a declared union.');
    } else {
      if (!persons.has(parentId)) add(diagnostics, 'UNKNOWN_PERSON', `${path}/parentId`, 'A parent must reference a declared person.');
      if (certainty === 'unknown') add(diagnostics, 'IDENTIFIED_PARENT_CERTAINTY', `${path}/certainty`, 'Use reported or uncertain for an identified candidate parent.');
      if (parentId === childId) add(diagnostics, 'SELF_PARENTAGE', path, 'A person cannot be their own genetic parent.');
      const edge = `${parentId}\u0000${childId}`;
      if (edges.has(edge)) add(diagnostics, 'DUPLICATE_PARENTAGE', path, 'Do not repeat the same directed parentage relationship.');
      edges.add(edge);
    }
    if (own(parentage, 'unionId')) {
      const union = unions.get(parentage.unionId);
      if (!union) {
        add(diagnostics, 'UNKNOWN_UNION', `${path}/unionId`, 'Reference a declared union.');
      } else {
        if (parentId !== null && !union.memberIds.includes(parentId)) add(diagnostics, 'UNION_PARENT_MISMATCH', `${path}/parentId`, 'The specified parent is not a member of the referenced union.');
        if (union.memberIds.includes(childId)) add(diagnostics, 'UNION_CHILD_MEMBER', `${path}/childId`, 'A child attributed to a union cannot be a member of that union.');
      }
    }
  });
  if (diagnostics.length) return finish(diagnostics);
  if (hasDirectedCycle(persons, document.parentages)) {
    add(diagnostics, 'DIRECTED_PARENTAGE_CYCLE', '/parentages', 'Declared genetic parentage must not make a person their own ancestor.');
  }
  return finish(diagnostics);
}
