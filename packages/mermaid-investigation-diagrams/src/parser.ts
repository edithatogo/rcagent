import { KINDS, emptyModel, type Attributes, type DiagramKind, type DiagramModel, type Scalar, type Value } from './model.js';

export const LIMITS = Object.freeze({ sourceBytes: 262144, nodes: 128, edges: 256, points: 4096, label: 2000 });
const IDENTIFIER = /^[A-Za-z][A-Za-z0-9_-]{0,63}$/;

/** XML 1.0 text cannot contain lone surrogates, noncharacters or C0 controls. */
export function isXmlText(value: string): boolean {
  return Array.from(value).every(character => {
    const point = character.codePointAt(0) ?? 0;
    return point === 9 || point === 10 || point === 13 ||
      (point >= 0x20 && point <= 0xd7ff) || (point >= 0xe000 && point <= 0xfffd) ||
      (point >= 0x10000 && point <= 0x10ffff);
  });
}

function fail(message: string): never { throw new Error(message); }

/** Whitespace separates tokens except inside a JSON string or scalar array. */
function tokens(line: string): string[] {
  const output: string[] = [];
  let start = -1;
  let quoted = false;
  let escaped = false;
  let bracket = 0;
  for (let i = 0; i < line.length; i++) {
    const char = line[i];
    if (start < 0 && /\s/.test(char ?? '')) continue;
    if (start < 0) start = i;
    if (quoted) {
      if (escaped) escaped = false;
      else if (char === '\\') escaped = true;
      else if (char === '"') quoted = false;
    } else if (char === '"') quoted = true;
    else if (char === '[') bracket++;
    else if (char === ']') { if (--bracket < 0) fail('unmatched array bracket'); }
    else if (/\s/.test(char ?? '') && bracket === 0) {
      output.push(line.slice(start, i)); start = -1;
    }
    if (bracket > 1) fail('nested values are unsupported');
  }
  if (quoted || bracket !== 0) fail('unterminated string or array');
  if (start >= 0) output.push(line.slice(start));
  return output;
}

function scalar(value: unknown): value is Scalar {
  return value === null || typeof value === 'boolean' || typeof value === 'string' ||
    (typeof value === 'number' && Number.isFinite(value));
}

function parseValue(token: string): Value {
  if (token.length > LIMITS.label * 4) fail('value exceeds size limit');
  if (token === '+' || token === '-') return token;
  if (/^(?:["\[\d.+-]|true$|false$|null$|NaN$|Infinity$)/.test(token)) {
    let value: unknown;
    try { value = JSON.parse(token); } catch { return fail('invalid JSON scalar or array'); }
    if (scalar(value)) {
      if (typeof value === 'string' && !isXmlText(value)) fail('invalid Unicode or control character');
      return value;
    }
    if (Array.isArray(value) && value.length <= LIMITS.points && value.every(scalar)) {
      if (value.some(item => typeof item === 'string' && !isXmlText(item))) fail('invalid Unicode or control character');
      return value;
    }
    return fail('only finite scalars and scalar arrays are supported');
  }
  if (!/^[A-Za-z_?][A-Za-z0-9_.:/?-]*$/.test(token) && !['+', '-'].includes(token)) {
    fail('invalid unquoted value');
  }
  return token;
}

function identifier(token: string | undefined): string {
  if (!token || !IDENTIFIER.test(token)) return fail('invalid identifier');
  return token;
}

function label(token: string | undefined): string {
  if (!token?.startsWith('"')) return fail('label must be a JSON quoted string');
  const value = parseValue(token);
  if (typeof value !== 'string' || value.length > LIMITS.label || !value.trim()) {
    return fail('label must be nonempty and bounded');
  }
  if (/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/.test(value)) fail('control character in label');
  return value;
}

function attributes(parts: string[], target: Attributes = {}): Attributes {
  for (const part of parts) {
    const match = /^([A-Za-z][A-Za-z0-9]*)=(.+)$/.exec(part);
    if (!match?.[1] || !match[2]) fail('expected key=value attribute');
    const key = match[1];
    if (['__proto__', 'constructor', 'prototype'].includes(key) || Object.hasOwn(target, key)) {
      fail(`duplicate or reserved attribute ${key}`);
    }
    target[key] = parseValue(match[2]);
  }
  return target;
}

/** Parse the documented extension grammar; semantic validation is a separate layer. */
export function parseDiagram(source: string, expectedKind?: DiagramKind): DiagramModel {
  if (typeof source !== 'string' || new TextEncoder().encode(source).length > LIMITS.sourceBytes) {
    fail('diagram source exceeds size limit');
  }
  if (!isXmlText(source)) fail('invalid Unicode or control character in source');
  const lines = source.replaceAll('\r\n', '\n').split('\n');
  let model: DiagramModel | undefined;
  const headings = new Set<string>();
  for (const [index, raw] of lines.entries()) {
    const line = raw.trim();
    if (!line || (line.startsWith('%%') && !line.startsWith('%%{'))) continue;
    try {
      if (!model) {
        const kind = KINDS.find(candidate => line === `${candidate}-beta`);
        if (!kind || (expectedKind !== undefined && expectedKind !== kind)) fail('unknown or mismatched diagram keyword');
        model = emptyModel(kind);
        continue;
      }
      const parts = tokens(line);
      const command = parts[0];
      if (['title', 'accTitle', 'accDescr'].includes(command ?? '')) {
        if (parts.length !== 2 || headings.has(command ?? '')) fail('duplicate or malformed title/description');
        headings.add(command ?? '');
        if (command === 'accDescr') model.description = label(parts[1]);
        else if (command === 'accTitle') model.accessibilityTitle = label(parts[1]);
        else model.title = label(parts[1]);
      } else if (command === 'node') {
        if (parts.length < 4) fail('node requires id, type and label');
        model.nodes.push({ id: identifier(parts[1]), type: identifier(parts[2]), label: label(parts[3]), attributes: attributes(parts.slice(4)) });
      } else if (command === 'edge') {
        if (parts.length < 6 || parts[3] !== '->') fail('edge requires id, source -> target and label');
        model.edges.push({ id: identifier(parts[1]), from: identifier(parts[2]), to: identifier(parts[4]), label: label(parts[5]), attributes: attributes(parts.slice(6)) });
      } else if (command === 'loop') {
        if (parts.length < 3) fail('loop requires id and ordered edge ids');
        model.loops.push({ id: identifier(parts[1]), edges: parts.slice(2).map(identifier) });
      } else if (command === 'option') {
        if (parts.length < 2) fail('option requires attributes');
        attributes(parts.slice(1), model.options);
      } else if (command === 'series') {
        if (model.series || parts.length < 4) fail('one named series with at least two points is required');
        const values = parts.slice(2).map(part => {
          const value = parseValue(part);
          if (value !== null && typeof value !== 'number') fail('series values must be numbers or null');
          return value;
        });
        model.series = { name: label(parts[1]), values };
      } else if (command === 'baseline') {
        if (model.baseline !== null || parts.length !== 2) fail('duplicate or malformed baseline');
        const value = parseValue(parts[1] ?? '');
        if (typeof value !== 'number' || !Number.isSafeInteger(value) || value < 2) fail('baseline must be an integer of at least two');
        model.baseline = value;
      } else fail(`unsupported statement ${command ?? ''}`);
      if (model.nodes.length > LIMITS.nodes || model.edges.length > LIMITS.edges ||
          model.loops.length > LIMITS.edges || (model.series?.values.length ?? 0) > LIMITS.points) {
        fail('diagram element limit exceeded');
      }
    } catch (error) {
      throw new Error(`line ${index + 1}: ${error instanceof Error ? error.message : 'invalid diagram'}`);
    }
  }
  if (!model) fail('missing diagram keyword');
  return model;
}
