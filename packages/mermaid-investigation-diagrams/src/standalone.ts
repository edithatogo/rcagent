/** Resource policy for the supplied CLI/browser hosts, not arbitrary Mermaid integrations. */
import type { Mermaid } from 'mermaid';
import { KINDS } from './model.js';
import { isXmlText, LIMITS } from './parser.js';

const SVG_NS = 'http://www.w3.org/2000/svg';
const TAGS = new Set(['svg', 'g', 'defs', 'marker', 'path', 'rect', 'text', 'tspan',
  'title', 'desc', 'line', 'polyline', 'polygon', 'circle', 'ellipse', 'style']);
const ATTRIBUTES = new Set(['id', 'class', 'width', 'height', 'viewbox', 'role', 'style',
  'x', 'y', 'x1', 'y1', 'x2', 'y2', 'cx', 'cy', 'r', 'rx', 'ry', 'd', 'points', 'dx', 'dy',
  'fill', 'fill-rule', 'fill-opacity', 'stroke', 'stroke-width', 'stroke-dasharray',
  'stroke-dashoffset', 'stroke-linecap', 'stroke-linejoin', 'opacity', 'transform',
  'font-family', 'font-size', 'font-weight', 'text-anchor', 'dominant-baseline',
  'refx', 'refy', 'markerwidth', 'markerheight', 'markerunits', 'orient',
  'marker-start', 'marker-mid', 'marker-end', 'preserveaspectratio']);

export function assertStandaloneDiagramSource(source: string): void {
  if (typeof source !== 'string' || new TextEncoder().encode(source).length > LIMITS.sourceBytes || !isXmlText(source)) {
    throw new Error('Invalid or oversized standalone diagram source');
  }
  // Mermaid consumes configuration before the extension parser sees the text.
  // This host deliberately accepts neither YAML frontmatter nor init directives.
  if (/%%\s*\{/u.test(source) || /^\s*---(?:\s|$)/mu.test(source)) {
    throw new Error('Standalone source configuration/frontmatter is unsupported; use title/accTitle/accDescr statements');
  }
  const header = source.split(/\r?\n/u).map(line => line.trim()).find(line => line && !line.startsWith('%%'));
  const keyword = header?.split(/\s+/u)[0];
  if (!KINDS.some(kind => keyword === `${kind}-beta`)) {
    throw new Error('Standalone rendering requires a registered investigation extension');
  }
}

function assertLocalCss(value: string, ids?: ReadonlySet<string>): void {
  // Generated styles need no escapes or comments. Reject them instead of
  // attempting a second CSS parser with different escape/token semantics.
  if (/[\\\u0000-\u0008\u000b\u000c\u000e-\u001f]/u.test(value) || value.includes('/*')) {
    throw new Error('Standalone SVG forbids escaped or commented CSS');
  }
  const remainder = value.replace(
    /\burl\s*\(\s*(?:"(#[A-Za-z_][A-Za-z0-9_.:-]*)"|'(#[A-Za-z_][A-Za-z0-9_.:-]*)'|(#[A-Za-z_][A-Za-z0-9_.:-]*))\s*\)/giu,
    (_whole: string, quoted: string | undefined, single: string | undefined, bare: string | undefined) => {
      const target = quoted ?? single ?? bare ?? '';
      if (ids && !ids.has(target.slice(1))) throw new Error('Standalone SVG has an unresolved local resource reference');
      return '';
    },
  );
  if (/\burl\s*\(|(?:image(?:-set)?|src|expression)\s*\(/iu.test(remainder) ||
      remainder.replace(/@keyframes\b/giu, '').includes('@')) {
    throw new Error('Standalone SVG forbids external or unsupported CSS resources');
  }
}

/** Validate before saving/mounting; literal source text is retained as text. */
export function assertStandaloneSvg(document: Document): void {
  const root = document.documentElement;
  if (!root || root.localName !== 'svg' || root.namespaceURI !== SVG_NS || document.doctype ||
      document.createTreeWalker(document, 64).nextNode()) {
    throw new Error('Standalone output must be SVG without document types or processing instructions');
  }
  const elements = Array.from(document.getElementsByTagName('*'));
  const ids = new Set(elements.map(element => element.getAttribute('id')).filter((id): id is string => id !== null));
  for (const element of elements) {
    if (element.namespaceURI !== SVG_NS || !TAGS.has(element.localName)) {
      throw new Error(`Standalone SVG contains an unsupported or executable element: ${element.localName}`);
    }
    // Mermaid includes unused theme selectors referencing optional gradients.
    // Stylesheet fragments stay local; actual element references must resolve.
    if (element.localName === 'style') assertLocalCss(element.textContent ?? '');
    for (const attribute of Array.from(element.attributes)) {
      const name = attribute.name.toLowerCase();
      if (name === 'xmlns' && attribute.value === SVG_NS) continue;
      if (attribute.namespaceURI !== null || name.startsWith('on') || name === 'href') {
        throw new Error('Standalone SVG forbids active, namespaced or href attributes');
      }
      // Mermaid's native SVG text renderer emits these two presentation values
      // on text spans. Keep this exception scoped to inert text styling.
      if (name === 'font-style') {
        if (!['text', 'tspan'].includes(element.localName) || !['normal', 'italic'].includes(attribute.value)) {
          throw new Error('Standalone SVG contains an unsupported font-style declaration');
        }
        assertLocalCss(attribute.value, ids);
        continue;
      }
      if (/^(?:data|aria)-[a-z0-9_-]+$/u.test(name)) continue;
      if (!ATTRIBUTES.has(name)) throw new Error(`Standalone SVG contains an unsupported attribute: ${name}`);
      assertLocalCss(attribute.value, ids);
    }
  }
}

/** Call after registration. The host owns this Mermaid instance and fixed theme. */
export async function renderStandaloneInvestigationDiagram(
  mermaid: Mermaid, id: string, source: string, theme: 'default' | 'dark' = 'default',
): Promise<{ svg: string; diagramType: string }> {
  assertStandaloneDiagramSource(source);
  if (!/^[A-Za-z][A-Za-z0-9_-]{0,127}$/u.test(id) || !['default', 'dark'].includes(theme)) {
    throw new Error('Invalid standalone diagram ID or theme');
  }
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', theme, themeCSS: '' });
  const parsed = await mermaid.parse(source);
  if (!parsed || !KINDS.some(kind => parsed.diagramType === `rcagent-${kind}`)) {
    throw new Error('Standalone rendering requires a registered investigation extension');
  }
  const { svg } = await mermaid.render(id, source);
  if (/<!doctype|<\?/iu.test(svg)) throw new Error('Standalone SVG forbids document types and processing instructions');
  assertStandaloneSvg(new window.DOMParser().parseFromString(svg, 'image/svg+xml'));
  return { svg, diagramType: parsed.diagramType };
}
