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
    const match = /^(?:->|[A-Za-z_][A-Za-z0-9_-]*|[0-9]+|[=,?:])/u.exec(line.slice(index));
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

function attributes(tokens, start, allowed, required, line) {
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
    if (name !== 'source' && values.length !== 1) fail(`Attribute ${name} takes one value.`, line, values[1]);
    if (values.some((token) => token.type !== 'word')) fail(`Attribute ${name} takes unquoted vocabulary or identifiers.`, line, values[0]);
    result[name] = name === 'source' ? values.map((token) => token.value) : values[0].value;
  }
  for (const name of required) if (!Object.hasOwn(result, name)) fail(`Required attribute ${name} is missing.`, line);
  return result;
}

/** Parse one bounded pedigree-beta document into its validated canonical model. */
export function parsePedigree(text) {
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
      if (word(tokens, 1, line, 'synthetic') !== 'synthetic') fail('This profile admits explicitly declared synthetic data only.', line, tokens[1]);
    } else if (['id', 'proband', 'consultand'].includes(command)) {
      once(command, line); exact(tokens, 2, line);
      document[{ id: 'id', proband: 'probandId', consultand: 'consultandId' }[command]] = word(tokens, 1, line, 'identifier');
    } else if (['title', 'accTitle', 'accDescr', 'shade'].includes(command)) {
      once(command, line);
      const start = tokens[1]?.value === ':' ? 2 : 1;
      exact(tokens, start + 1, line);
      document[{ title: 'title', accTitle: 'accessibilityTitle', accDescr: 'description', shade: 'shadingFinding' }[command]] = quoted(tokens, start, line, 'text');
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
      pending.push({ personId, command, observation, line });
    } else if (command === 'finding') {
      const id = word(tokens, 1, line, 'finding identifier');
      const personId = word(tokens, 2, line, 'person identifier');
      const label = quoted(tokens, 3, line, 'finding label');
      const attrs = attributes(tokens, 4, ['status', 'source'], ['status', 'source'], line);
      pending.push({ personId, command, observation: { id, label, status: attrs.status, sourceRefs: attrs.source }, line });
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
      const attrs = attributes(tokens, 5, ['certainty', 'source', 'union'], ['certainty', 'source'], line);
      const parentage = { id, kind: 'genetic', parentId, childId, certainty: attrs.certainty, sourceRefs: attrs.source };
      if (Object.hasOwn(attrs, 'union')) parentage.unionId = attrs.union;
      document.parentages.push(parentage);
    } else {
      fail(`Unsupported declaration ${command}; this subset supports explicit genetic parentage only.`, line, tokens[0]);
    }
  }
  if (!header) fail('Expected pedigree-beta header.', 1);
  if (!metadata.has('data')) fail("Declare 'data synthetic' explicitly before this profile can render the source.", 1);
  const persons = new Map(document.persons.map((person) => [person.id, person]));
  for (const { personId, command, observation, line } of pending) {
    const person = persons.get(personId);
    if (!person) fail(`${command} references an undeclared person ${personId}.`, line);
    if (command === 'finding') {
      if (!person.findings) person.findings = [];
      person.findings.push(observation);
    } else {
      if (Object.hasOwn(person, command)) fail(`Duplicate ${command} observation for ${personId}.`, line);
      person[command] = observation;
    }
  }
  const result = validatePedigree(document);
  if (!result.valid) {
    const first = result.diagnostics[0];
    throw new PedigreeSyntaxError(`${first.code} at ${first.path || '/'}: ${first.message}`, 1, 1, result.diagnostics);
  }
  return document;
}
