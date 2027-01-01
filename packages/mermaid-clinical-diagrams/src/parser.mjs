import { PEDIGREE_SCHEMA_VERSION, validatePedigree } from './pedigree.mjs';

export const PEDIGREE_MAX_SOURCE_LENGTH = 100_000;
export const PEDIGREE_MAX_LINES = 1_200;
export const PEDIGREE_MAX_LINE_LENGTH = 8_192;

/** An input error, with a stable location and optional canonical diagnostics. */
export class PedigreeSyntaxError extends Error {
  constructor(message, line = 1, column = 1, diagnostics = []) {
    super(`Pedigree line ${line}, column ${column}: ${message}`);
    this.name = 'PedigreeSyntaxError';
    this.line = line;
    this.column = column;
    this.code = diagnostics.length ? 'PEDIGREE_DOMAIN' : 'PEDIGREE_SYNTAX';
    this.diagnostics = diagnostics;
  }
}

const fail = (message, line, token) => { throw new PedigreeSyntaxError(message, line, token?.column ?? 1); };

// Line-oriented grammar: strings use JSON escaping, %% comments exist only
// outside quoted strings. Nothing is evaluated or interpolated.
function tokensOf(line, lineNumber) {
  const tokens = [];
  let index = 0;
  while (index < line.length) {
    if (/\s/u.test(line[index])) { index += 1; continue; }
    if (line.startsWith('%%{', index)) fail('Configuration directives are not supported.', lineNumber, { column: index + 1 });
    if (line.startsWith('%%', index)) break;
    const column = index + 1;
    if (line[index] === '"') {
      const start = index;
      index += 1;
      let closed = false;
      while (index < line.length) {
        if (line[index] === '\\') { index += 2; continue; }
        if (line[index] === '"') { index += 1; closed = true; break; }
        index += 1;
      }
      if (!closed) fail('Unterminated quoted string.', lineNumber, { column });
      let value;
      try { value = JSON.parse(line.slice(start, index)); }
      catch { fail('Use a valid JSON-quoted string.', lineNumber, { column }); }
      tokens.push({ type: 'string', value, column });
      continue;
    }
    const match = /^(?:->|[A-Za-z_][A-Za-z0-9_-]*|[0-9]+(?:\.[0-9]+)?|[=,?:])/u.exec(line.slice(index));
    if (!match) fail('Unexpected character; quote text and separate declarations by lines.', lineNumber, { column });
    const value = match[0];
    tokens.push({ type: /^(?:->|[=,?:])$/u.test(value) ? 'punctuation' : 'word', value, column });
    index += value.length;
  }
  return tokens;
}

function word(tokens, index, line, label) {
  const token = tokens[index];
  if (!token || token.type !== 'word') fail(`Expected ${label}.`, line, token);
  return token.value;
}

function quoted(tokens, index, line, label) {
  const token = tokens[index];
  if (!token || token.type !== 'string') fail(`Expected JSON-quoted ${label}.`, line, token);
  return token.value;
}

function exact(tokens, count, line) {
  if (tokens.length !== count) fail('Unexpected or missing declaration arguments.', line, tokens[count]);
}

function identifiers(tokens, start, line, label) {
  const values = [word(tokens, start, line, label)];
  let next = start + 1;
  while (tokens[next]?.value === ',') {
    values.push(word(tokens, next + 1, line, label)); next += 2;
  }
  return { values, next };
}

function attributes(tokens, start, allowed, required, line, types = {}) {
  const result = Object.create(null);
  let index = start;
  while (index < tokens.length) {
    const name = word(tokens, index, line, 'attribute name');
    if (!allowed.includes(name)) fail(`Unsupported attribute ${name}.`, line, tokens[index]);
    if (Object.hasOwn(result, name)) fail(`Duplicate attribute ${name}.`, line, tokens[index]);
    if (tokens[index + 1]?.value !== '=') fail(`Expected '=' after ${name}.`, line, tokens[index + 1]);
    index += 2;
    const values = [];
    do {
      if (values.length) index += 1;
      const token = tokens[index];
      if (!token || !['word', 'string'].includes(token.type)) fail(`Expected a value for ${name}.`, line, token);
      values.push(token);
      index += 1;
    } while (tokens[index]?.value === ',');
    const type = types[name] ?? (name === 'source' ? 'ids' : 'word');
    if (type !== 'ids' && values.length !== 1) fail(`Attribute ${name} takes one value.`, line, values[1]);
    if (type === 'text') {
      if (values[0].type !== 'string') fail(`Attribute ${name} takes JSON-quoted text.`, line, values[0]);
      result[name] = values[0].value;
    } else if (type === 'literal') {
      result[name] = values[0].value;
    } else {
      if (values.some((token) => token.type !== 'word')) fail(`Attribute ${name} takes unquoted vocabulary or identifiers.`, line, values[0]);
      if (type === 'number') {
        if (!/^[0-9]+(?:\.[0-9]+)?$/u.test(values[0].value) || !Number.isFinite(Number(values[0].value))) fail(`Attribute ${name} takes a finite nonnegative decimal number.`, line, values[0]);
        result[name] = Number(values[0].value);
      } else if (type === 'boolean') {
        if (!['true', 'false'].includes(values[0].value)) fail(`Attribute ${name} takes true or false.`, line, values[0]);
        result[name] = values[0].value === 'true';
      } else result[name] = type === 'ids' ? values.map((token) => token.value) : values[0].value;
    }
  }
  for (const name of required) if (!Object.hasOwn(result, name)) fail(`Required attribute ${name} is missing.`, line);
  return result;
}

/** Parse one bounded pedigree-beta document into its validated canonical model. */
export function parsePedigree(text, options = {}) {
  if (typeof text !== 'string') throw new TypeError('Pedigree source must be a string.');
  if (text.length > PEDIGREE_MAX_SOURCE_LENGTH) fail(`Source exceeds ${PEDIGREE_MAX_SOURCE_LENGTH} UTF-16 code units.`, 1);
  const lines = text.replace(/\r\n?/gu, '\n').split('\n');
  if (lines.length > PEDIGREE_MAX_LINES) fail(`Source exceeds ${PEDIGREE_MAX_LINES} lines.`, 1);
  const document = {
    schemaVersion: PEDIGREE_SCHEMA_VERSION,
    kind: 'pedigree',
    notationProfile: 'nsgc-pedigree-2008-2022-2025corr',
    dataClassification: 'synthetic',
    id: 'Pedigree',
    title: 'Synthetic pedigree',
    sources: [], persons: [], unions: [], parentages: [],
  };
  const metadata = new Set();
  const pending = [];
  const nested = [];
  const dates = [];
  const append = (name, value) => { (document[name] ??= []).push(value); };
  const supplied = (attrs, mapping = {}) => {
    const result = { sourceRefs: attrs.source };
    for (const [key, value] of Object.entries(attrs)) if (key !== 'source') result[mapping[key] ?? key] = value;
    return result;
  };
  let header = false;
  const once = (name, line) => {
    if (metadata.has(name)) fail(`Duplicate ${name} declaration.`, line);
    metadata.add(name);
  };
  for (let index = 0; index < lines.length; index += 1) {
    const line = index + 1;
    if (lines[index].length > PEDIGREE_MAX_LINE_LENGTH) fail(`Line exceeds ${PEDIGREE_MAX_LINE_LENGTH} UTF-16 code units.`, line);
    const tokens = tokensOf(lines[index], line);
    if (!tokens.length) continue;
    const command = word(tokens, 0, line, 'declaration keyword');
    if (!header) {
      if (command !== 'pedigree-beta') fail('Expected pedigree-beta header.', line, tokens[0]);
      exact(tokens, 1, line);
      header = true;
      continue;
    }
    if (command === 'data') {
      once(command, line); exact(tokens, 2, line);
      const classification = word(tokens, 1, line, 'synthetic or clinical');
      if (!['synthetic', 'clinical'].includes(classification)) fail('Declare data synthetic or clinical explicitly.', line, tokens[1]);
      document.dataClassification = classification;
    } else if (['id', 'proband', 'consultand'].includes(command)) {
      once(command, line); exact(tokens, 2, line);
      document[{ id: 'id', proband: 'probandId', consultand: 'consultandId' }[command]] = word(tokens, 1, line, 'identifier');
    } else if (['title', 'accTitle', 'accDescr', 'shade'].includes(command)) {
      once(command, line);
      const start = tokens[1]?.value === ':' ? 2 : 1;
      exact(tokens, start + 1, line);
      document[{ title: 'title', accTitle: 'accessibilityTitle', accDescr: 'description', shade: 'shadingFinding' }[command]] = quoted(tokens, start, line, 'text');
    } else if (command === 'shadeConditions') {
      once(command, line);
      const list = identifiers(tokens, 1, line, 'condition identifier'); exact(tokens, list.next, line);
      document.shadingConditions = list.values;
    } else if (command === 'source') {
      exact(tokens, 3, line);
      document.sources.push({ id: word(tokens, 1, line, 'source identifier'), label: quoted(tokens, 2, line, 'source label'), kind: 'synthetic-fixture' });
    } else if (command === 'person') {
      const id = word(tokens, 1, line, 'person identifier');
      const label = quoted(tokens, 2, line, 'person label');
      const attrs = attributes(tokens, 3, ['symbol', 'source', 'life', 'birthOrder'], ['symbol', 'source'], line);
      const person = { id, label, displaySymbol: attrs.symbol, sourceRefs: attrs.source };
      if (Object.hasOwn(attrs, 'life')) person.lifeStatus = attrs.life;
      if (Object.hasOwn(attrs, 'birthOrder')) {
        if (!/^[0-9]+$/u.test(attrs.birthOrder)) fail('birthOrder must be a positive integer.', line);
        person.birthOrder = Number(attrs.birthOrder);
      }
      document.persons.push(person);
    } else if (['gender', 'sexAssignedAtBirth'].includes(command)) {
      const personId = word(tokens, 1, line, 'person identifier');
      const status = word(tokens, 2, line, 'observation status');
      const hasValue = tokens[3]?.type === 'string';
      const attrs = attributes(tokens, hasValue ? 4 : 3, ['source'], ['source'], line);
      const observation = { status, sourceRefs: attrs.source };
      if (hasValue) observation.value = quoted(tokens, 3, line, 'reported observation');
      pending.push({ targetId: personId, kind: 'person', field: command, value: observation, line });
    } else if (command === 'finding') {
      const id = word(tokens, 1, line, 'finding identifier');
      const personId = word(tokens, 2, line, 'person identifier');
      const label = quoted(tokens, 3, line, 'finding label');
      const attrs = attributes(tokens, 4, ['status', 'source', 'condition', 'carrier', 'clinical'], ['status', 'source'], line);
      pending.push({ targetId: personId, kind: 'person', field: 'findings', value: { id, label, ...supplied(attrs, { condition: 'conditionId', carrier: 'carrierStatus', clinical: 'clinicalStatus' }) }, many: true, line });
    } else if (command === 'molecular') {
      const id = word(tokens, 1, line, 'molecular-result identifier');
      const personId = word(tokens, 2, line, 'person identifier');
      const label = quoted(tokens, 3, line, 'molecular-result label');
      const attrs = attributes(tokens, 4, ['status', 'gene', 'variant', 'zygosity', 'interpretation', 'condition', 'source'], ['status', 'source'], line,
        { gene: 'text', variant: 'text', zygosity: 'literal', interpretation: 'text' });
      pending.push({ targetId: personId, kind: 'person', field: 'molecularResults', value: { id, label, ...supplied(attrs, { condition: 'conditionId' }) }, many: true, line });
    } else if (command === 'union') {
      const id = word(tokens, 1, line, 'union identifier');
      const memberIds = [word(tokens, 2, line, 'member identifier'), word(tokens, 3, line, 'member identifier')];
      const attrs = attributes(tokens, 4, ['certainty', 'source', 'consanguinity'], ['certainty', 'source'], line);
      const union = { id, memberIds, certainty: attrs.certainty, sourceRefs: attrs.source };
      if (Object.hasOwn(attrs, 'consanguinity')) union.consanguinity = { status: attrs.consanguinity, sourceRefs: [...attrs.source] };
      document.unions.push(union);
    } else if (command === 'parent') {
      const id = word(tokens, 1, line, 'parentage identifier');
      const parentId = tokens[2]?.value === '?' ? null : word(tokens, 2, line, 'parent identifier or ?');
      if (tokens[3]?.value !== '->') fail("Expected '->' before child identifier.", line, tokens[3]);
      const childId = word(tokens, 4, line, 'child identifier');
      const attrs = attributes(tokens, 5, ['certainty', 'source', 'union', 'kind', 'contribution', 'donor', 'role', 'gestationalRole', 'hypothesis'], ['certainty', 'source'], line, { donor: 'boolean' });
      const parentage = { id, kind: attrs.kind ?? 'genetic', parentId, childId, ...supplied(attrs, { union: 'unionId', hypothesis: 'hypothesisId' }) };
      document.parentages.push(parentage);
    } else if (command === 'condition' || command === 'hypothesis') {
      const id = word(tokens, 1, line, `${command} identifier`);
      const label = quoted(tokens, 2, line, `${command} label`);
      const attrs = attributes(tokens, 3, ['source'], ['source'], line);
      append(command === 'condition' ? 'conditions' : 'parentageHypotheses', { id, label, sourceRefs: attrs.source });
    } else if (command === 'multipleBirth') {
      const id = word(tokens, 1, line, 'multiple-birth identifier');
      const members = identifiers(tokens, 2, line, 'member identifier');
      const attrs = attributes(tokens, members.next, ['zygosity', 'source'], ['zygosity', 'source'], line);
      append('multipleBirths', { id, memberIds: members.values, zygosity: attrs.zygosity, sourceRefs: attrs.source });
    } else if (command === 'monozygotic') {
      const targetId = word(tokens, 1, line, 'multiple-birth identifier');
      const members = identifiers(tokens, 2, line, 'member identifier'); exact(tokens, members.next, line);
      pending.push({ targetId, kind: 'multipleBirth', field: 'monozygoticSubgroups', value: members.values, many: true, line });
    } else if (['adoption', 'evaluated', 'pregnancy', 'termination', 'reproductiveStatus'].includes(command)) {
      const targetId = word(tokens, 1, line, 'annotation target identifier');
      const attrs = attributes(tokens, 2, ['status', 'source'], ['status', 'source'], line);
      const kind = command === 'termination' ? 'union' : command === 'reproductiveStatus' ? 'person-or-union' : 'person';
      pending.push({ targetId, kind, field: command === 'pregnancy' ? 'reproductiveOutcome' : command, value: supplied(attrs), line });
    } else if (command === 'aggregate') {
      const targetId = word(tokens, 1, line, 'aggregate identifier');
      const attrs = attributes(tokens, 2, ['count', 'source'], ['count', 'source'], line);
      if (attrs.count !== 'n' && !/^[0-9]+$/u.test(attrs.count)) fail('An aggregate count must be an integer or n for an unspecified count.', line);
      pending.push({ targetId, kind: 'person', field: 'groupCount', value: { value: attrs.count === 'n' ? null : Number(attrs.count), sourceRefs: attrs.source }, line });
    } else if (command === 'age' || command === 'gestation') {
      const targetId = word(tokens, 1, line, 'person identifier');
      const attrs = attributes(tokens, 2, ['status', 'value', 'unit', 'qualifier', 'source'], ['status', 'source'], line, { value: 'number' });
      const item = { targetId, kind: 'person', field: command === 'age' ? 'age' : 'gestationalAge', value: supplied(attrs), line };
      if (command === 'gestation') nested.push(item); else pending.push(item);
    } else if (command === 'episode') {
      const id = word(tokens, 1, line, 'episode identifier');
      const targetId = word(tokens, 2, line, 'union identifier');
      const label = quoted(tokens, 3, line, 'episode label');
      const attrs = attributes(tokens, 4, ['source'], ['source'], line);
      pending.push({ targetId, kind: 'union', field: 'episodes', value: { id, label, sourceRefs: attrs.source }, many: true, line });
    } else if (command === 'date') {
      const targetId = word(tokens, 1, line, 'date target identifier');
      const field = word(tokens, 2, line, 'date field');
      if (!['birth', 'death', 'ageAsOf', 'outcome', 'start', 'end', 'termination'].includes(field)) fail('Unsupported date field.', line, tokens[2]);
      const attrs = attributes(tokens, 3, ['status', 'value', 'qualifier', 'source'], ['status', 'source'], line, { value: 'text' });
      dates.push({ targetId, field, value: supplied(attrs), line });
    } else if (command === 'reproduction') {
      const id = word(tokens, 1, line, 'reproductive-event identifier');
      const label = quoted(tokens, 2, line, 'reproductive-event label');
      const attrs = attributes(tokens, 3, ['method', 'children', 'parentages', 'source'], ['method', 'children', 'source'], line, { children: 'ids', parentages: 'ids' });
      append('reproductiveEvents', { id, label, ...supplied(attrs, { children: 'childIds', parentages: 'parentageIds' }) });
    } else {
      fail(`Unsupported declaration ${command}.`, line, tokens[0]);
    }
  }
  if (!header) fail('Expected pedigree-beta header.', 1);
  if (!metadata.has('data')) fail("Declare 'data synthetic' or 'data clinical' explicitly before rendering the source.", 1);
  for (const source of document.sources) source.kind = document.dataClassification === 'clinical' ? 'supplied-record' : 'synthetic-fixture';
  if (!metadata.has('title') && document.dataClassification === 'clinical') document.title = 'Clinical pedigree';
  const persons = new Map(document.persons.map((person) => [person.id, person]));
  const unions = new Map(document.unions.map(union => [union.id, union]));
  const groups = new Map((document.multipleBirths ?? []).map(group => [group.id, group]));
  const assign = (target, field, value, targetId, line, many = false) => {
    if (many) (target[field] ??= []).push(value);
    else {
      if (Object.hasOwn(target, field)) fail(`Duplicate ${field} observation for ${targetId}.`, line);
      target[field] = value;
    }
  };
  for (const { targetId, kind, field, value, line, many } of pending) {
    const target = kind === 'person' ? persons.get(targetId) : kind === 'union' ? unions.get(targetId)
      : kind === 'multipleBirth' ? groups.get(targetId) : persons.get(targetId) ?? unions.get(targetId);
    if (!target) fail(`${field} references an undeclared ${kind} ${targetId}.`, line);
    assign(target, field, value, targetId, line, many);
  }
  for (const { targetId, field, value, line } of nested) {
    const person = persons.get(targetId);
    if (!person) fail(`gestation references an undeclared person ${targetId}.`, line);
    if (!person.reproductiveOutcome) fail(`gestation requires an explicit pregnancy declaration for ${targetId}.`, line);
    assign(person.reproductiveOutcome, field, value, targetId, line);
  }
  const episodes = new Map(document.unions.flatMap(union => (union.episodes ?? []).map(episode => [episode.id, episode])));
  for (const { targetId, field, value, line } of dates) {
    let target; let property;
    if (field === 'birth' || field === 'death') {
      target = persons.get(targetId); property = `${field}Date`;
    } else if (field === 'start' || field === 'end') {
      target = episodes.get(targetId); property = field;
    } else if (field === 'termination') {
      target = unions.get(targetId)?.termination; property = 'date';
    } else if (field === 'outcome') {
      target = persons.get(targetId)?.reproductiveOutcome; property = 'date';
    } else {
      target = persons.get(targetId)?.age; property = 'asOf';
    }
    if (!target) fail(`date ${field} requires an explicitly declared matching target ${targetId}.`, line);
    assign(target, property, value, targetId, line);
  }
  const result = validatePedigree(document, { ...options, operation: options?.operation ?? 'parse' });
  if (!result.valid) {
    const first = result.diagnostics[0];
    throw new PedigreeSyntaxError(`${first.code} at ${first.path || '/'}: ${first.message}`, 1, 1, result.diagnostics);
  }
  return document;
}
