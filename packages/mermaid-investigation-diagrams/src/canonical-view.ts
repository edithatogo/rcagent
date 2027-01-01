/** Canonical evidence projection belongs to Python; existing TS validators own diagram structure. */
import type { Mermaid } from 'mermaid';
import { isXmlText, LIMITS, parseDiagram } from './parser.js';
import { KINDS, type DiagramModel, type DiagramAnalysis } from './model.js';
import { analyseStamp } from './stamp.js';
import { validateFaulttree } from './faulttree.js';
import { validateEventtree } from './eventtree.js';
import { validateCausalloop } from './causalloop.js';
import { validateFram } from './fram.js';
import { validateXmrchart } from './xmrchart.js';
import { parseDomainstorytelling, validateDomainstorytelling } from './domainstorytelling.js';
import { parseBpmn, validateBpmn } from './bpmn/index.js';
import { assertStandaloneSvg, renderStandaloneInvestigationDiagram } from './standalone.js';

export interface CanonicalView {
  schema_version: 'investigation-view-1';
  method: string;
  profile: string;
  record_fingerprint: string;
  input_fingerprint: string;
  data_class: 'generated_synthetic';
  mermaid: string;
  reading: Record<string, unknown>;
  reading_json: string;
  limitations: string[];
  view_fingerprint: string;
}

const MAX_BYTES = 2 * 1024 * 1024;
const HASH = /^sha256:[0-9a-f]{64}$/u;
const FIELDS = ['schema_version', 'method', 'profile', 'record_fingerprint', 'input_fingerprint',
  'data_class', 'mermaid', 'reading', 'reading_json', 'limitations', 'view_fingerprint'].sort();
const SVG_NS = 'http://www.w3.org/2000/svg';

function object(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === 'object' && !Array.isArray(value) &&
    (Object.getPrototypeOf(value) === Object.prototype || Object.getPrototypeOf(value) === null);
}

function fail(message: string): never { throw new Error(`Canonical view: ${message}`); }

function identityText(value: unknown, label: string): string {
  if (typeof value !== 'string' || !value.trim() || value.length > 128) fail(`${label} is invalid`);
  return value;
}

function fingerprintText(value: unknown): string {
  if (typeof value !== 'string' || !HASH.test(value)) fail('fingerprint is invalid');
  return value;
}

/** Bound depth and preserve only ordinary JSON values before serialising untrusted input. */
function json(value: unknown, depth = 0, ancestors = new Set<object>()): void {
  if (depth > 32) fail('JSON nesting exceeds limit');
  if (value === null || typeof value === 'boolean') return;
  if (typeof value === 'number') {
    if (!Number.isFinite(value)) fail('nonfinite number');
    if (Math.abs(value) > Number.MAX_SAFE_INTEGER || Object.is(value, -0)) fail('unsupported numeric fidelity');
    return;
  }
  if (typeof value === 'string') { if (!isXmlText(value) || value.length > MAX_BYTES) fail('invalid or oversized text'); return; }
  if (!Array.isArray(value) && !object(value)) fail('ordinary JSON values required');
  if (ancestors.has(value)) fail('cyclic JSON');
  ancestors.add(value);
  const values = Array.isArray(value) ? value : Object.entries(value).flatMap(([key, child]) => [key, child]);
  if (values.length > 32_768) fail('too many JSON elements');
  for (const child of values) json(child, depth + 1, ancestors);
  ancestors.delete(value);
}

function equal(left: unknown, right: unknown): boolean {
  if (Object.is(left, right)) return true;
  if (Array.isArray(left) && Array.isArray(right)) return left.length === right.length && left.every((child, index) => equal(child, right[index]));
  if (!object(left) || !object(right)) return false;
  const keys = Object.keys(left).sort(), other = Object.keys(right).sort();
  return keys.length === other.length && keys.every((key, index) => key === other[index] && equal(left[key], right[key]));
}

/** Exact reading_json bytes retain Python numeric spelling; the digest envelope has strings only. */
export async function validateCanonicalView(input: unknown): Promise<CanonicalView> {
  json(input);
  const serialized = JSON.stringify(input);
  if (new TextEncoder().encode(serialized).length > MAX_BYTES) fail('payload exceeds byte limit');
  const value: unknown = JSON.parse(serialized);
  json(value);
  if (!object(value) || Object.keys(value).sort().join('|') !== FIELDS.join('|')) fail('fields are invalid');
  if (new TextEncoder().encode(JSON.stringify(value)).length > MAX_BYTES) fail('payload exceeds byte limit');
  if (value.schema_version !== 'investigation-view-1' || value.data_class !== 'generated_synthetic') fail('unsupported schema or data class');
  const method = identityText(value.method, 'method');
  const profile = identityText(value.profile, 'profile');
  const recordFingerprint = fingerprintText(value.record_fingerprint);
  const inputFingerprint = fingerprintText(value.input_fingerprint);
  const viewFingerprint = fingerprintText(value.view_fingerprint);
  if (typeof value.mermaid !== 'string' || new TextEncoder().encode(value.mermaid).length > LIMITS.sourceBytes) fail('diagram source is invalid or oversized');
  if (typeof value.reading_json !== 'string' || !object(value.reading)) fail('reading record is invalid');
  if (!Array.isArray(value.limitations) || value.limitations.length > 64) fail('limitations are invalid');
  const limitations = value.limitations.map((item: unknown) => {
    if (typeof item !== 'string' || !item.trim() || item.length > 2_000) fail('limitations are invalid');
    return item;
  });
  let reading: unknown;
  try { reading = JSON.parse(value.reading_json); } catch { fail('reading_json is invalid'); }
  json(reading);
  if (!object(reading) || !equal(value.reading, reading)) fail('reading and reading_json differ');
  const envelope = Object.fromEntries(Object.keys(value).sort().filter(key => key !== 'reading' && key !== 'view_fingerprint').map(key => [key, value[key]]));
  const bytes = new TextEncoder().encode(JSON.stringify(envelope));
  const digest = [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))].map(byte => byte.toString(16).padStart(2, '0')).join('');
  if (viewFingerprint !== `sha256:${digest}`) fail('content fingerprint mismatch');
  // This checked snapshot was detached before the asynchronous digest operation.
  return {
    schema_version: value.schema_version, method, profile,
    record_fingerprint: recordFingerprint, input_fingerprint: inputFingerprint,
    data_class: value.data_class, mermaid: value.mermaid,
    reading, reading_json: value.reading_json, limitations, view_fingerprint: viewFingerprint,
  };
}

/** Indentation is presentation only; the Python adapter owns factor and evidence semantics. */
function validateIshikawaSource(source: string): void {
  const lines = (source.endsWith('\n') ? source.slice(0, -1) : source).split('\n');
  if (lines.shift() !== 'ishikawa-beta' || lines.length < 2 || lines.length > 160) fail('native Ishikawa requires a bounded generated tree');
  let previousIndent = 2;
  for (const [index, line] of lines.entries()) {
    const row = /^( {2,})(\S[^\r\n]*)$/u.exec(line);
    if (!row) fail('native Ishikawa requires space-indented literal labels');
    const indent = row[1]!.length, label = row[2]!;
    if (indent % 2 !== 0 || (index < 2 && indent !== 2) || indent > previousIndent + 2) fail('native Ishikawa indentation skips a declared parent');
    if (!/^(?:[\p{L}\p{N} .,;_/?()-]|#(?:0|[1-9][0-9]{0,6});)+$/u.test(label)) fail('native Ishikawa labels require the generated literal encoding');
    const decoded = label.replace(/#([0-9]+);/gu, (_entity: string, digits: string) => {
      const code = Number(digits);
      if (code > 0x10ffff) fail('native Ishikawa label has an invalid entity');
      return String.fromCodePoint(code);
    });
    if (!isXmlText(decoded) || [...decoded].length > 4096) fail('native Ishikawa label exceeds text bounds');
    previousIndent = indent;
  }
}

const DIRECTIVE_ESCAPE = new Set(['"', '\\', '/', 'b', 'f', 'n', 'r', 't']);
const HEX_DIGIT = /^[0-9a-fA-F]$/u;

/** Replace complete single-line quoted strings with `""` in O(n) time without regex backtracking. */
function maskQuotedStrings(source: string, allowEscapes: boolean): string {
  const parts: string[] = [];
  let cursor = 0;
  let i = 0;
  while (i < source.length) {
    if (source[i] !== '"') {
      i++;
      continue;
    }
    let j = i + 1;
    let closed = false;
    while (j < source.length) {
      const ch = source[j]!;
      if (ch === '\r' || ch === '\n') break;
      if (ch === '"') {
        closed = true;
        j++;
        break;
      }
      if (allowEscapes && ch === '\\') {
        const next = source[j + 1];
        if (!next) break;
        if (DIRECTIVE_ESCAPE.has(next)) {
          j += 2;
          continue;
        }
        if (next === 'u' && j + 5 < source.length) {
          const hex = source.slice(j + 2, j + 6);
          if ([...hex].every(c => HEX_DIGIT.test(c))) {
            j += 6;
            continue;
          }
        }
        break;
      }
      j++;
    }
    if (closed) {
      parts.push(source.slice(cursor, i), '""');
      cursor = j;
      i = j;
    } else {
      i++;
    }
  }
  parts.push(source.slice(cursor));
  return parts.join('');
}

/** Admit bounded generated native presentations or an existing registered extension. */
export function canonicalSourceKind(source: string): 'flowchart' | 'ishikawa' | 'extension' {
  if (!isXmlText(source) || new TextEncoder().encode(source).length > LIMITS.sourceBytes ||
      /%%\s*\{|^\s*---(?:\s|$)/mu.test(source)) fail('source configuration or invalid text');
  const first = source.split(/\r?\n/u).map(line => line.trim()).find(line => line && !line.startsWith('%%'));
  // The native tree has only literal lines; its stricter alphabet prevents diagram directives.
  if (first === 'ishikawa-beta') { validateIshikawaSource(source); return 'ishikawa'; }
  const nativeFlowchart = /^flowchart\s+(?:TB|TD|LR|RL|BT)$/u.test(first ?? '');
  const registeredExtension = KINDS.some(kind => first === `${kind}-beta` || first?.startsWith(`${kind}-beta `));
  // Literal labels are not directives. Native line grammar remains exact;
  // registered extensions retain their existing JSON-string parser/validators.
  // Only complete quoted strings are masked for this directive-word check.
  const directiveSource = nativeFlowchart ? maskQuotedStrings(source, false)
    : registeredExtension ? maskQuotedStrings(source, true) : source;
  const hasDirective = directiveSource
    .split(/[\n;]/u)
    .some(segment => /^(?:click|style|classDef|class|linkStyle)\b/iu.test(segment.trimStart()));
  if (hasDirective ||
      /@\s*\{|<\/?[A-Za-z!]|\x60|!\[/u.test(source)) fail('active or styled source is unsupported');
  if (nativeFlowchart) {
    const statements = source.split(/\r?\n/u).map(line => line.trim()).filter(line => line && !line.startsWith('%%')).slice(1);
    const nodes = new Set<string>(), endpoints: string[][] = [];
    for (const line of statements) {
      if (/^acc(?:Title|Descr): [^\r\n]*$/u.test(line)) continue;
      const node = /^(n\d+)\["[^"]*"\]$/u.exec(line);
      if (node) {
        if (nodes.has(node[1]!)) fail('duplicate native node');
        nodes.add(node[1]!); continue;
      }
      const edge = /^(n\d+) -\. "[^"]*" \.-> (n\d+)$/u.exec(line);
      if (edge) { endpoints.push([edge[1]!, edge[2]!]); continue; }
      fail('native source must use generated node and declared relationship statements');
    }
    if (!nodes.size || nodes.size > 160 || endpoints.length > 256) fail('native graph exceeds node or edge bounds');
    if (endpoints.some(pair => pair.some(endpoint => !nodes.has(endpoint)))) fail('native relationship endpoint is undeclared');
    return 'flowchart';
  }
  if (registeredExtension) return 'extension';
  return fail('unsupported diagram syntax');
}

export interface CanonicalMethodValidation {
  view: CanonicalView;
  sourceKind: ReturnType<typeof canonicalSourceKind>;
  model: DiagramModel | null;
  analysis: DiagramAnalysis | null;
}

/** Check only the portable presentation projection, not its original source record. */
function validateRenderedBindings(view: CanonicalView, model: DiagramModel, implicitRelationshipKind?: string): void {
  const bindings = view.reading.bindings, relationships = view.reading.relationships;
  if (!Array.isArray(bindings) || !Array.isArray(relationships)) fail('rendered bindings and relationships are required');
  const nodes = bindings.map((row: unknown) => object(row) ? {
    id: row.id, type: row.kind, label: row.display_label, attributes: row.attributes,
  } : null);
  const edges = relationships.map((row: unknown) => object(row) ? {
    id: row.id, from: row.from_id, to: row.to_id, label: row.meaning, attributes: row.attributes,
  } : null);
  if (!equal(nodes, model.nodes) || !equal(edges, model.edges)) fail('rendered bindings or relationships differ from source');
  for (const row of bindings) {
    if (!object(row) || !object(row.attributes) || row.canonical_id !== row.attributes.canonicalId) {
      fail('rendered binding identity differs from source');
    }
  }
  for (const row of relationships) {
    if (!object(row) || !object(row.attributes) || row.kind !== (implicitRelationshipKind ?? row.attributes.kind) ||
        row.status !== row.attributes.status || row.statement_id !== row.attributes.canonicalId) {
      fail('rendered relationship attributes differ from source');
    }
  }
}

/**
 * DOM-free consumer admission for canonical envelopes and registered method structure.
 * Fingerprint consistency and this structural check do not authenticate a source,
 * replay the original canonical record, or establish a complete methodological analysis.
 */
export async function validateCanonicalMethodView(input: unknown): Promise<CanonicalMethodValidation> {
  const view = await validateCanonicalView(input);
  const sourceKind = canonicalSourceKind(view.mermaid);
  const first = view.mermaid.split(/\r?\n/u).map(line => line.trim()).find(line => line && !line.startsWith('%%'));
  const stampSource = /^stamp-beta(?:\s|$)/u.test(first ?? '');
  if (view.method === 'stamp' || view.profile === 'mit-control-worksheet-1' || stampSource) {
    if (view.method !== 'stamp' || view.profile !== 'mit-control-worksheet-1' || !stampSource || sourceKind !== 'extension') {
      fail('STAMP method, profile and source kind must agree');
    }
    const model = parseDiagram(view.mermaid, 'stamp');
    if (view.reading.mode !== model.options.mode) fail('STAMP reading and source mode differ');
    if (!equal(model, view.reading.render_model)) fail('STAMP parsed source and reading model differ');
    validateRenderedBindings(view, model);
    return { view, sourceKind, model, analysis: analyseStamp(model) };
  }
  const faulttreeSource = /^faulttree-beta(?:\s|$)/u.test(first ?? '');
  if (view.method === 'faulttree' || view.profile === 'nasa-faulttree-structure-1' || faulttreeSource) {
    if (view.method !== 'faulttree' || view.profile !== 'nasa-faulttree-structure-1' || !faulttreeSource || sourceKind !== 'extension') {
      fail('FTA method, profile and source kind must agree');
    }
    const model = parseDiagram(view.mermaid, 'faulttree');
    if (!equal(model, view.reading.render_model)) fail('FTA parsed source and reading model differ');
    validateRenderedBindings(view, model, 'decomposition');
    // This canonical profile is structural only, including absence of a
    // numerical placeholder. The broader existing extension accepts null.
    if ([...model.nodes, ...model.edges].some(item => Object.hasOwn(item.attributes, 'probability'))) {
      fail('FTA structure profile excludes probability declarations');
    }
    return { view, sourceKind, model, analysis: validateFaulttree(model) };
  }
  const eventtreeSource = /^eventtree-beta(?:\s|$)/u.test(first ?? '');
  if (view.method === 'eventtree' || view.profile === 'iec-eventtree-structure-1' || eventtreeSource) {
    if (view.method !== 'eventtree' || view.profile !== 'iec-eventtree-structure-1' || !eventtreeSource || sourceKind !== 'extension') {
      fail('ETA method, profile and source kind must agree');
    }
    const model = parseDiagram(view.mermaid, 'eventtree');
    if (!equal(model, view.reading.render_model)) fail('ETA parsed source and reading model differ');
    validateRenderedBindings(view, model, 'branch');
    return { view, sourceKind, model, analysis: validateEventtree(model) };
  }
  const causalloopSource = /^causalloop-beta(?:\s|$)/u.test(first ?? '');
  if (view.method === 'causalloop' || view.profile === 'system-dynamics-cld-1' || causalloopSource) {
    if (view.method !== 'causalloop' || view.profile !== 'system-dynamics-cld-1' || !causalloopSource || sourceKind !== 'extension') {
      fail('CLD method, profile and source kind must agree');
    }
    const model = parseDiagram(view.mermaid, 'causalloop');
    if (!equal(model, view.reading.render_model)) fail('CLD parsed source and reading model differ');
    validateRenderedBindings(view, model, 'influence');
    return { view, sourceKind, model, analysis: validateCausalloop(model) };
  }
  const framSource = /^fram-beta(?:\s|$)/u.test(first ?? '');
  if (view.method === 'fram' || view.profile === 'hollnagel-fram-coupling-1' || framSource) {
    if (view.method !== 'fram' || view.profile !== 'hollnagel-fram-coupling-1' || !framSource || sourceKind !== 'extension') {
      fail('FRAM method, profile and source kind must agree');
    }
    const model = parseDiagram(view.mermaid, 'fram');
    if (!equal(model, view.reading.render_model)) fail('FRAM parsed source and reading model differ');
    validateRenderedBindings(view, model, 'coupling');
    return { view, sourceKind, model, analysis: validateFram(model) };
  }
  const xmrchartSource = /^xmrchart-beta(?:\s|$)/u.test(first ?? '');
  if (view.method === 'xmrchart' || view.profile === 'wheeler-xmr-monitoring-1' || xmrchartSource) {
    if (view.method !== 'xmrchart' || view.profile !== 'wheeler-xmr-monitoring-1' || !xmrchartSource || sourceKind !== 'extension') {
      fail('XmR method, profile and source kind must agree');
    }
    const model = parseDiagram(view.mermaid, 'xmrchart');
    if (!equal(model, view.reading.render_model)) fail('XmR parsed source and reading model differ');
    return { view, sourceKind, model, analysis: validateXmrchart(model) };
  }
  const dstSource = /^domainstorytelling-beta(?:\s|$)/u.test(first ?? '');
  if (view.method === 'domainstorytelling' || view.profile === 'domain-storytelling-narrative-1' || dstSource) {
    if (view.method !== 'domainstorytelling' || view.profile !== 'domain-storytelling-narrative-1' || !dstSource || sourceKind !== 'extension') {
      fail('Domain Storytelling method, profile and source kind must agree');
    }
    const model = parseDomainstorytelling(view.mermaid);
    if (!equal(model, view.reading.render_model)) fail('Domain Storytelling parsed source and reading model differ');
    return { view, sourceKind, model, analysis: validateDomainstorytelling(model) };
  }
  const bpmnSource = /^bpmn-beta(?:\s|$)/u.test(first ?? '');
  if (view.method === 'bpmn' || view.profile === 'bpmn-review-process-1' || bpmnSource) {
    if (view.method !== 'bpmn' || view.profile !== 'bpmn-review-process-1' || !bpmnSource || sourceKind !== 'extension') {
      fail('BPMN method, profile and source kind must agree');
    }
    const model = parseBpmn(view.mermaid);
    return { view, sourceKind, model, analysis: validateBpmn(model) };
  }
  return { view, sourceKind, model: null, analysis: null };
}

// Native SVG labels can retain decimal entities as visible text. Mermaid
// wraps even inside an entity, so read across spans but write only text nodes.
function restoreNativeLabels(document: Document): void {
  const entity = /&#([0-9]{1,7});/uy;
  for (const label of Array.from(document.querySelectorAll('text'))) {
    const raw = label.textContent ?? '';
    if (!raw.includes('&#')) continue;
    const walker = document.createTreeWalker(label, 4); // SHOW_TEXT
    let cursor = 0, end = 0;
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      end += node.nodeValue?.length ?? 0;
      let value = '';
      while (cursor < end) {
        entity.lastIndex = cursor;
        const match = entity.exec(raw);
        if (!match) { value += raw[cursor++]; continue; }
        const code = Number(match[1]);
        if (code > 0x10ffff || !isXmlText(String.fromCodePoint(code))) fail('invalid native label entity');
        value += String.fromCodePoint(code);
        cursor = entity.lastIndex;
      }
      node.nodeValue = value;
    }
  }
}

export async function renderCanonicalView(
  mermaid: Mermaid, id: string, input: unknown, theme: 'default' | 'dark' = 'default',
): Promise<{ svg: string; diagramType: string; view: CanonicalView }> {
  if (!/^[A-Za-z][A-Za-z0-9_-]{0,127}$/u.test(id) || !['default', 'dark'].includes(theme)) fail('invalid diagram ID or theme');
  const { view, sourceKind: kind } = await validateCanonicalMethodView(input);
  let result: { svg: string; diagramType: string };
  if (kind === 'extension') {
    result = await renderStandaloneInvestigationDiagram(mermaid, id, view.mermaid, theme);
  } else {
    mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', theme, themeCSS: '', htmlLabels: false,
      look: 'classic', fontFamily: 'Arial, sans-serif', fontSize: 16,
      ishikawa: { useMaxWidth: false, diagramPadding: 24 },
      maxEdges: 256, maxTextSize: LIMITS.sourceBytes,
      flowchart: { htmlLabels: false, useMaxWidth: false, curve: 'linear', wrappingWidth: 320 },
      themeVariables: { useGradient: false, fontFamily: 'Arial, sans-serif', fontSize: '16px',
        mainBkg: theme === 'dark' ? '#172554' : '#eff6ff',
        primaryColor: theme === 'dark' ? '#172554' : '#eff6ff',
        primaryTextColor: theme === 'dark' ? '#f8fafc' : '#111827',
        primaryBorderColor: theme === 'dark' ? '#94a3b8' : '#475569',
        secondaryColor: theme === 'dark' ? '#1e293b' : '#f8fafc',
        secondaryTextColor: theme === 'dark' ? '#f8fafc' : '#111827',
        secondaryBorderColor: theme === 'dark' ? '#94a3b8' : '#475569',
        tertiaryColor: theme === 'dark' ? '#0f172a' : '#ffffff',
        tertiaryTextColor: theme === 'dark' ? '#f8fafc' : '#111827',
        tertiaryBorderColor: theme === 'dark' ? '#94a3b8' : '#475569',
        lineColor: theme === 'dark' ? '#cbd5e1' : '#334155',
        textColor: theme === 'dark' ? '#f8fafc' : '#111827',
        edgeLabelBackground: theme === 'dark' ? '#0b1120' : '#ffffff',
        clusterBkg: theme === 'dark' ? '#0f172a' : '#f1f5f9',
        clusterBorder: theme === 'dark' ? '#94a3b8' : '#475569' } });
    const parsed = await mermaid.parse(view.mermaid);
    if (!parsed || parsed.diagramType !== (kind === 'flowchart' ? 'flowchart-v2' : 'ishikawa')) fail('native parser identity mismatch');
    const rendered = await mermaid.render(id, view.mermaid);
    result = { svg: rendered.svg, diagramType: parsed.diagramType };
  }
  if (/<!doctype|<\?/iu.test(result.svg)) fail('SVG document instructions are unsupported');
  const document = new window.DOMParser().parseFromString(result.svg, 'image/svg+xml');
  if (document.querySelector('parsererror')) fail('malformed rendered SVG');
  if (kind !== 'extension') {
    // Mermaid inserts Neo shadows even for classic diagrams. Discard only
    // the renderer's two unused definitions before validating the actual output.
    for (const filter of Array.from(document.querySelectorAll('svg > defs > filter'))) {
      if (filter.parentElement?.parentElement === document.documentElement &&
          (filter.id === `${id}-drop-shadow` || filter.id === `${id}-drop-shadow-small`)) filter.remove();
    }
  }
  assertStandaloneSvg(document);
  const svg = document.documentElement;
  const box = (svg.getAttribute('viewBox') ?? '').trim().split(/[\s,]+/u).map(Number);
  if (box.length !== 4 || !box.every(Number.isFinite) || (box[2] ?? 0) <= 0 || (box[3] ?? 0) <= 0) fail('SVG has no finite positive viewBox');
  if (kind !== 'extension') {
    restoreNativeLabels(document);
    const background = document.createElementNS(SVG_NS, 'rect');
    background.setAttribute('x', String(box[0])); background.setAttribute('y', String(box[1]));
    background.setAttribute('width', String(box[2])); background.setAttribute('height', String(box[3]));
    background.setAttribute('fill', theme === 'dark' ? '#0b1120' : '#ffffff');
    background.setAttribute('data-background', 'canonical'); svg.prepend(background);
  }
  svg.setAttribute('width', String(box[2]));
  svg.setAttribute('height', String(box[3]));
  svg.setAttribute('style', `max-width:none;width:${box[2]}px;height:${box[3]}px`);
  let title: Element | null = svg.querySelector('title');
  if (!title) { title = document.createElementNS(SVG_NS, 'title'); svg.prepend(title); }
  if (!title.textContent?.trim()) title.textContent = `${view.method} — generated synthetic investigation view`;
  title.setAttribute('id', `${id}-canonical-title`);
  svg.setAttribute('role', 'graphics-document document');
  svg.setAttribute('aria-labelledby', `${id}-canonical-title`);
  const description = document.createElementNS(SVG_NS, 'desc');
  description.setAttribute('id', `${id}-canonical-description`);
  description.textContent = [
    `${view.method}: ${view.profile}. Source-bound synthetic representation.`,
    'Nodes preserve declared entity states. Relationships labelled field or provenance are stored references. Declared support, contradiction and evaluation relationships do not demonstrate causation.',
    ...view.limitations, 'Complete source-bound reading record:', view.reading_json,
    'Complete diagram declarations:', view.mermaid,
  ].join('\n\n');
  svg.append(description);
  svg.setAttribute('aria-describedby', `${id}-canonical-description`);
  const metadata = document.createElementNS(SVG_NS, 'desc');
  metadata.setAttribute('data-canonical-view', 'true');
  metadata.textContent = JSON.stringify(view);
  svg.append(metadata);
  assertStandaloneSvg(document);
  const serialized = new window.XMLSerializer().serializeToString(svg);
  if (new TextEncoder().encode(serialized).length > 8 * MAX_BYTES) fail('rendered SVG exceeds byte limit');
  return { svg: serialized, diagramType: result.diagramType, view };
}
