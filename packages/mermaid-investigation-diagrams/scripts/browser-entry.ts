/** Hosted-browser example host. The public registration path and Mermaid renderer are exercised unchanged. */
import mermaid from 'mermaid';
import { investigationDiagrams, registerInvestigationDiagrams, renderStandaloneInvestigationDiagram } from '../dist/index.js';
import type { DiagramAnalysis, DiagramModel } from '../dist/index.js';
import { renderCanonicalView } from '../dist/canonical-view.js';
import type { CanonicalView } from '../dist/canonical-view.js';

interface Fixture { name: string; source: string }
interface Rendered {
  fixture: string; theme: 'default' | 'dark'; diagramType: string;
  model: DiagramModel; analysis: DiagramAnalysis;
}
interface Qualification {
  fixtures: Fixture[];
  registrations: string[];
  ready: Promise<void>;
  current: Rendered | null;
  renderFixture(name: string, theme: 'default' | 'dark'): Promise<Rendered>;
  renderSource(name: string, source: string, theme: 'default' | 'dark'): Promise<Rendered>;
}
declare global { interface Window { mermaidQualification: Qualification } }

function required<T extends HTMLElement>(id: string): T {
  const node = document.getElementById(id);
  if (!node) throw new Error(`Missing example-host element ${id}`);
  return node as T;
}

const viewport = required<HTMLDivElement>('diagram-viewport');
const caption = required<HTMLElement>('diagram-caption');
const alternative = required<HTMLPreElement>('reading-alternative');
const sourceView = required<HTMLPreElement>('source-declarations');
const status = required<HTMLOutputElement>('render-status');
const example = required<HTMLSelectElement>('diagram-select');
const themeControl = required<HTMLSelectElement>('theme-select');
let serial = 0;

function metadata(svg: SVGSVGElement): { source: DiagramModel; analysis: DiagramAnalysis } {
  const desc = svg.querySelector('desc[data-source-metadata="true"]');
  if (!desc) throw new Error('Rendered SVG did not preserve its marked source metadata');
  const value: unknown = JSON.parse(desc.textContent ?? '');
  if (!value || typeof value !== 'object' || !('source' in value) || !('analysis' in value)) {
    throw new Error('Rendered SVG has malformed source metadata');
  }
  return value as { source: DiagramModel; analysis: DiagramAnalysis };
}

function textAlternative(model: DiagramModel, analysis: DiagramAnalysis): string {
  return [
    model.accessibilityTitle || model.title || `${model.kind} diagram`,
    model.description,
    'The following records preserve supplied declarations, evidence, uncertainty and calculated interpretation. A relationship is not, by itself, proof of causation or effectiveness.',
    'Complete diagram model:', JSON.stringify(model, null, 2),
    'Calculated interpretation:', JSON.stringify(analysis, null, 2),
  ].filter(Boolean).join('\n\n');
}

async function renderSource(name: string, source: string, theme: 'default' | 'dark'): Promise<Rendered> {
  status.textContent = 'Rendering…';
  document.documentElement.dataset.theme = theme;
  themeControl.value = theme;
  const result = await renderStandaloneInvestigationDiagram(mermaid, `qualification-${++serial}`, source, theme);
  const parsedSvg = new DOMParser().parseFromString(result.svg, 'image/svg+xml');
  if (parsedSvg.querySelector('parsererror')) throw new Error('Mermaid returned malformed SVG');
  const svg = parsedSvg.documentElement;
  if (svg.namespaceURI !== 'http://www.w3.org/2000/svg' || svg.localName !== 'svg') throw new Error('Mermaid did not return an SVG surface');
  const mounted = document.importNode(svg, true) as unknown as SVGSVGElement;
  const record = metadata(mounted);
  caption.textContent = record.source.title || `${record.source.kind} diagram`;
  viewport.setAttribute('aria-label', `${record.source.accessibilityTitle || caption.textContent} — diagram viewport`);
  alternative.textContent = textAlternative(record.source, record.analysis);
  sourceView.textContent = source;
  viewport.replaceChildren(mounted);
  viewport.scrollTo(0, 0);
  await document.fonts.ready;
  const current: Rendered = { fixture: name, theme, diagramType: result.diagramType, model: record.source, analysis: record.analysis };
  window.mermaidQualification.current = current;
  status.textContent = `Rendered ${record.source.kind} in ${theme === 'dark' ? 'dark' : 'light'} colours.`;
  return current;
}

async function renderFixture(name: string, theme: 'default' | 'dark'): Promise<Rendered> {
  const fixture = window.mermaidQualification.fixtures.find(item => item.name === name);
  if (!fixture) throw new Error(`Unknown example ${name}`);
  example.value = name;
  return renderSource(name, fixture.source, theme);
}

async function boot(): Promise<void> {
  await registerInvestigationDiagrams(mermaid);
  const response = await fetch('/fixtures.json');
  if (!response.ok) throw new Error('Could not read the checked-in examples');
  const fixtures: Fixture[] = await response.json();
  window.mermaidQualification.fixtures = fixtures;
  for (const fixture of fixtures) {
    const option = document.createElement('option');
    option.value = fixture.name; option.textContent = fixture.name.replace(/\.mmd$/u, ''); example.appendChild(option);
  }
  if (!fixtures.length) throw new Error('No executable examples are available');
  await renderFixture(fixtures[0]!.name, 'default');
}

window.mermaidQualification = {
  fixtures: [], registrations: investigationDiagrams.map(definition => definition.id),
  current: null, ready: Promise.resolve(), renderFixture, renderSource,
};
window.mermaidQualification.ready = boot();
required<HTMLFormElement>('diagram-controls').addEventListener('submit', event => {
  event.preventDefault();
  void renderFixture(example.value, themeControl.value === 'dark' ? 'dark' : 'default').catch((error: unknown) => {
    status.textContent = error instanceof Error ? error.message : String(error);
    viewport.replaceChildren();
  });
});


/** Canonical projections share this existing hosted-only presentation surface. */
interface CanonicalFixture { name: string; view: unknown }
interface CanonicalQualification {
  fixtures: CanonicalFixture[];
  ready: Promise<void>;
  current: CanonicalView | null;
  renderFixture(name: string, theme: 'default' | 'dark'): Promise<CanonicalView>;
  renderView(view: unknown, theme: 'default' | 'dark'): Promise<CanonicalView>;
}
declare global { interface Window { canonicalQualification: CanonicalQualification } }

async function renderCanonical(view: unknown, theme: 'default' | 'dark'): Promise<CanonicalView> {
  const result = await renderCanonicalView(mermaid, `canonical-${++serial}`, view, theme);
  const parsed = new DOMParser().parseFromString(result.svg, 'image/svg+xml');
  const mounted = document.importNode(parsed.documentElement, true);
  const checked = result.view;
  document.documentElement.dataset.theme = theme;
  themeControl.value = theme;
  caption.textContent = `${checked.method} — ${checked.profile}`;
  viewport.setAttribute('aria-label', `${checked.method} — diagram viewport`);
  alternative.textContent = [
    `${checked.method}: generated synthetic representation`,
    'Source-bound declarations; relationships do not demonstrate causation or effectiveness.',
    'Complete reading record:', JSON.stringify(checked.reading, null, 2),
    'Record fingerprint:', checked.record_fingerprint,
    'Input fingerprint:', checked.input_fingerprint,
    'View fingerprint:', checked.view_fingerprint,
    'Limitations:', ...checked.limitations,
  ].join('\n\n');
  sourceView.textContent = checked.mermaid;
  viewport.replaceChildren(mounted);
  viewport.scrollTo(0, 0);
  await document.fonts.ready;
  window.canonicalQualification.current = checked;
  status.textContent = `Rendered synthetic ${checked.method} in ${theme === 'dark' ? 'dark' : 'light'} colours.`;
  return checked;
}

window.canonicalQualification = {
  fixtures: [], ready: Promise.resolve(), current: null, renderView: renderCanonical,
  async renderFixture(name, theme) {
    const fixture = this.fixtures.find(item => item.name === name);
    if (!fixture) throw new Error('Unknown canonical fixture');
    return renderCanonical(fixture.view, theme);
  },
};
window.canonicalQualification.ready = (async () => {
  const response = await fetch('/canonical-fixtures.json');
  if (!response.ok) throw new Error('Could not read canonical fixtures');
  const fixtures: unknown = await response.json();
  if (!Array.isArray(fixtures)) throw new Error('Canonical fixtures must be a list');
  const checked: CanonicalFixture[] = [];
  for (const value of fixtures) {
    if (!value || typeof value !== 'object' || !('name' in value) ||
        typeof value.name !== 'string' || !('view' in value)) throw new Error('Malformed canonical fixture');
    checked.push({ name: value.name, view: value.view });
  }
  window.canonicalQualification.fixtures = checked;
})();
