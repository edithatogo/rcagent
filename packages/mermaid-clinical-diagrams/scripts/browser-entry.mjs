import { createMermaid } from 'mermaid';
import { registerClinicalDiagrams, renderStandalonePedigree, assertStandaloneSvg } from '../src/index.mjs';

const mermaid = createMermaid();
const required = id => {
  const value = document.getElementById(id);
  if (!value) throw new Error(`Missing pedigree host element: ${id}`);
  return value;
};
const viewport = required('diagram-viewport');
const caption = required('diagram-caption');
const alternative = required('reading-alternative');
const sourceView = required('source-declarations');
const status = required('render-status');
const example = required('diagram-select');
const themeControl = required('theme-select');
let serial = 0;

async function renderSource(name, source, theme = 'default') {
  status.textContent = 'Rendering…';
  try {
    const result = await renderStandalonePedigree(mermaid, `pedigree-${++serial}`, source, theme);
    const parsed = new DOMParser().parseFromString(result.svg, 'image/svg+xml');
    if (parsed.querySelector('parsererror')) throw new Error('Malformed pedigree SVG');
    const mounted = document.importNode(parsed.documentElement, true);
    const model = result.document;
    document.documentElement.dataset.theme = theme;
    themeControl.value = theme;
    caption.textContent = model.title;
    viewport.setAttribute('aria-label', `${model.accessibilityTitle || model.title} — pedigree viewport`);
    alternative.textContent = [
      model.accessibilityTitle || model.title,
      model.description || '',
      'Original synthetic records. Symbols, observations and family relationships are supplied explicitly; the diagram does not calculate inheritance or clinical risk.',
      'Complete reading record:', JSON.stringify(model, null, 2),
    ].filter(Boolean).join('\n\n');
    sourceView.textContent = source;
    viewport.replaceChildren(mounted);
    viewport.scrollTo(0, 0);
    await document.fonts.ready;
    window.pedigreeQualification.current = { name, theme, diagramType: result.diagramType, document: model, warnings: result.warnings };
    status.textContent = `Rendered pedigree in ${theme === 'dark' ? 'dark' : 'light'} colours.${result.warnings.length ? ` ${result.warnings.map(item => item.message).join(' ')}` : ''}`;
    return window.pedigreeQualification.current;
  } catch (error) {
    viewport.replaceChildren(); alternative.textContent = ''; sourceView.textContent = '';
    window.pedigreeQualification.current = null;
    status.textContent = error instanceof Error ? error.message : 'Pedigree rendering failed';
    throw error;
  }
}

async function renderFixture(name, theme = 'default') {
  const fixture = window.pedigreeQualification.fixtures.find(item => item.name === name);
  if (!fixture) throw new Error('Unknown pedigree example');
  example.value = name;
  return renderSource(name, fixture.source, theme);
}

// Qualification-only native host seam. The supplied standalone host keeps its
// fixed theme policy; this exercises the public Mermaid configuration contract.
async function renderNative(source, config, id) {
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', ...config });
  const prepared = await mermaid.prepare(source);
  const model = prepared.parse.model;
  if (!model || model.kind !== 'pedigree') throw new Error('Native qualification requires a pedigree document');
  const result = await mermaid.render(id, source);
  assertStandaloneSvg(result.svg);
  return { ...result, document: model };
}

window.pedigreeQualification = { fixtures: [], ready: Promise.resolve(), current: null, renderSource, renderFixture, renderNative };
window.pedigreeQualification.ready = (async () => {
  await registerClinicalDiagrams(mermaid);
  const response = await fetch('/fixtures.json');
  if (!response.ok) throw new Error('Could not read pedigree examples');
  const fixtures = await response.json();
  if (!Array.isArray(fixtures) || !fixtures.length) throw new Error('No pedigree examples');
  window.pedigreeQualification.fixtures = fixtures;
  for (const fixture of fixtures) {
    const option = document.createElement('option');
    option.value = fixture.name; option.textContent = fixture.name.replace(/\.mmd$/u, '');
    example.appendChild(option);
  }
  await renderFixture(fixtures[0].name);
})();
required('diagram-controls').addEventListener('submit', event => {
  event.preventDefault();
  void renderFixture(example.value, themeControl.value === 'dark' ? 'dark' : 'default').catch(() => {});
});
