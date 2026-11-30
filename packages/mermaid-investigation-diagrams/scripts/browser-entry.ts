/** Hosted-browser example host. The public registration path and Mermaid renderer are exercised unchanged. */
import mermaid from 'mermaid';
import { investigationDiagrams, registerInvestigationDiagrams } from '../dist/index.js';
import type { DiagramAnalysis, DiagramModel } from '../dist/index.js';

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
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', theme });
  const parsed = await mermaid.parse(source);
  if (!parsed) throw new Error('Mermaid did not accept the supplied diagram');
  const result = await mermaid.render(`qualification-${++serial}`, source);
  const parsedSvg = new DOMParser().parseFromString(result.svg, 'image/svg+xml');
  if (parsedSvg.querySelector('parsererror')) throw new Error('Mermaid returned malformed SVG');
  const svg = parsedSvg.documentElement;
  if (svg.namespaceURI !== 'http://www.w3.org/2000/svg' || svg.localName !== 'svg') throw new Error('Mermaid did not return an SVG surface');
  if (svg.querySelector('script,foreignObject,iframe,image,a')) throw new Error('Unexpected executable or external SVG content');
  const mounted = document.importNode(svg, true) as unknown as SVGSVGElement;
  const record = metadata(mounted);
  caption.textContent = record.source.title || `${record.source.kind} diagram`;
  viewport.setAttribute('aria-label', `${record.source.accessibilityTitle || caption.textContent} — diagram viewport`);
  alternative.textContent = textAlternative(record.source, record.analysis);
  sourceView.textContent = source;
  viewport.replaceChildren(mounted);
  viewport.scrollTo(0, 0);
  await document.fonts.ready;
  const current: Rendered = { fixture: name, theme, diagramType: parsed.diagramType, model: record.source, analysis: record.analysis };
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
