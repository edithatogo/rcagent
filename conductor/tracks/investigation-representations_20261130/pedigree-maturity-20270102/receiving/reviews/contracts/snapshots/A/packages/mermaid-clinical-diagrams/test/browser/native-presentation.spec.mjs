import { test, expect } from '@playwright/test';
import { generatedPedigreeSource, E2_SEEDS } from '../generated-pedigree-cases.mjs';

const profiles = [
  { theme: 'default', fontFamily: 'serif', fontSize: '12px' },
  { theme: 'default', fontFamily: 'serif', fontSize: '24px' },
  { theme: 'dark', fontFamily: 'monospace', fontSize: '12px' },
  { theme: 'dark', fontFamily: 'monospace', fontSize: '24px' },
  { theme: 'base', fontFamily: 'sans-serif', fontSize: '12px' },
  { theme: 'base', fontFamily: 'sans-serif', fontSize: '24px' },
];
test.beforeEach(async ({ page }, info) => {
  await page.goto('/'); await page.evaluate(() => window.pedigreeQualification.ready);
  if (info.project.metadata.presentationScale === 2) await page.evaluate(() => { document.body.style.zoom = '2'; });
});

async function mount(page, source, profile, id = 'native-presentation') {
  return page.evaluate(async ({ source, profile, id }) => {
    const config = { theme: profile.theme, themeVariables: { fontFamily: profile.fontFamily, fontSize: profile.fontSize,
      ...(profile.theme === 'base' ? { primaryColor: '#ffffff', background: '#ffffff', primaryTextColor: '#172033', lineColor: '#172033' } : {}) } };
    const result = await window.pedigreeQualification.renderNative(source, config, id);
    const parsed = new DOMParser().parseFromString(result.svg, 'image/svg+xml');
    if (parsed.querySelector('parsererror')) throw new Error('Invalid native SVG');
    document.getElementById('diagram-viewport').replaceChildren(document.importNode(parsed.documentElement, true));
    await document.fonts.ready;
    return { document: result.document, warnings: result.warnings };
  }, { source, profile, id });
}

async function measure(page) {
  return page.evaluate(() => {
    const svg = document.querySelector('#diagram-viewport > svg'); const view = svg.viewBox.baseVal;
    const clipping = [];
    for (const element of svg.querySelectorAll('text, path, rect, circle, polygon, polyline, line')) {
      const box = element.getBBox();
      if (box.x < view.x - 1 || box.y < view.y - 1 || box.x + box.width > view.x + view.width + 1 || box.y + box.height > view.y + view.height + 1)
        clipping.push({ tag: element.localName, id: element.getAttribute('data-id'), text: element.textContent.slice(0, 100) });
    }
    const overflow = []; const fonts = new Set(); const colours = new Set();
    for (const person of svg.querySelectorAll('.pedigree-person')) {
      const glyph = person.querySelector('.pedigree-glyph').getBBox(); const centre = glyph.x + glyph.width / 2;
      for (const label of person.querySelectorAll('text.pedigree-label')) {
        const box = label.getBBox();
        if (box.x < centre - 101 || box.x + box.width > centre + 101) overflow.push(person.getAttribute('data-id'));
        fonts.add(getComputedStyle(label).fontSize); colours.add(getComputedStyle(label).fill);
      }
    }
    const luminance = colour => {
      const rgb = colour.match(/[\d.]+/gu).slice(0, 3).map(Number).map(value => value / 255)
        .map(value => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4);
      return rgb[0] * 0.2126 + rgb[1] * 0.7152 + rgb[2] * 0.0722;
    };
    const background = luminance(getComputedStyle(svg.querySelector('.pedigree-background')).fill);
    const contrast = [...colours].map(colour => { const ink = luminance(colour); return (Math.max(ink, background) + 0.05) / (Math.min(ink, background) + 0.05); });
    const missingReferences = [];
    for (const element of svg.querySelectorAll('[aria-labelledby], [aria-describedby]')) for (const attribute of ['aria-labelledby', 'aria-describedby'])
      for (const id of (element.getAttribute(attribute) ?? '').split(/\s+/u).filter(Boolean)) if (!document.getElementById(id)) missingReferences.push(id);
    return { clipping, overflow, fonts: [...fonts], contrast, missingReferences,
      metadata: JSON.parse(svg.querySelector('.pedigree-source-metadata').textContent).source,
      ids: [...svg.querySelectorAll('.pedigree-person')].map(element => element.getAttribute('data-id')),
      text: svg.textContent, width: view.width, height: view.height };
  });
}

for (const profile of profiles) for (const topology of ['wide', 'consanguineous']) {
  test(`native ${topology} ${profile.theme} ${profile.fontFamily} ${profile.fontSize}: measured unclipped presentation`, async ({ page }, info) => {
    const source = generatedPedigreeSource(topology, E2_SEEDS[0]);
    const rendered = await mount(page, source, profile); const observed = await measure(page);
    expect(rendered.warnings).toEqual([]); expect(observed.metadata).toEqual(rendered.document);
    expect(observed.ids.sort()).toEqual(rendered.document.persons.map(person => person.id).sort());
    expect(observed.clipping).toEqual([]); expect(observed.overflow).toEqual([]); expect(observed.missingReferences).toEqual([]);
    expect(observed.fonts).toEqual([profile.fontSize]);
    expect(observed.contrast.length).toBeGreaterThan(0);
    for (const contrast of observed.contrast) expect(contrast).toBeGreaterThanOrEqual(4.5);
    await info.attach('native-presentation-measurements.json', { body: JSON.stringify(observed, null, 2), contentType: 'application/json' });
    await info.attach('native-presentation.svg', { body: await page.locator('#diagram-viewport').innerHTML(), contentType: 'image/svg+xml' });
  });
}

test('two co-mounted native diagrams resolve their own accessible IDs without collisions', async ({ page }) => {
  const source = generatedPedigreeSource('multiple-unions', E2_SEEDS[0]);
  const result = await page.evaluate(async source => {
    const viewport = document.getElementById('diagram-viewport'); viewport.replaceChildren();
    const localMissing = [];
    for (const id of ['co-mounted-A', 'co-mounted-B']) {
      const result = await window.pedigreeQualification.renderNative(source, { theme: 'default' }, id);
      const parsed = new DOMParser().parseFromString(result.svg, 'image/svg+xml'); const svg = document.importNode(parsed.documentElement, true);
      const ownIds = new Set([svg.id, ...[...svg.querySelectorAll('[id]')].map(element => element.id)]);
      for (const element of svg.querySelectorAll('[aria-labelledby], [aria-describedby]')) for (const attribute of ['aria-labelledby', 'aria-describedby'])
        for (const reference of (element.getAttribute(attribute) ?? '').split(/\s+/u).filter(Boolean)) if (!ownIds.has(reference)) localMissing.push(reference);
      viewport.appendChild(svg);
    }
    return { ids: [...viewport.querySelectorAll('[id]')].map(element => element.id), count: viewport.querySelectorAll(':scope > svg').length, localMissing };
  }, source);
  expect(result.count).toBe(2); expect(new Set(result.ids).size).toBe(result.ids.length); expect(result.localMissing).toEqual([]);
});

test('print emulation retains supplied text, complete source and unclipped SVG', async ({ page }, info) => {
  const source = generatedPedigreeSource('multiple-unions', E2_SEEDS[0]);
  await mount(page, source, profiles[4]); const screen = await measure(page);
  await page.emulateMedia({ media: 'print' }); const printed = await measure(page);
  expect(printed.metadata).toEqual(screen.metadata); expect(printed.text).toBe(screen.text);
  expect(printed.clipping).toEqual([]); expect(printed.overflow).toEqual([]);
  await info.attach('print-emulation.json', { body: JSON.stringify({ screen, printed, scope: 'Chromium print media; not physical printer, PDF pagination or human usability validation' }, null, 2), contentType: 'application/json' });
});
