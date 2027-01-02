import { test, expect } from '@playwright/test';
import os from 'node:os';
import { createRequire } from 'node:module';
import { generatedPedigreeSource, E2_SEEDS } from '../generated-pedigree-cases.mjs';

const playwrightVersion = createRequire(import.meta.url)('@playwright/test/package.json').version;
const profiles = [
  { theme: 'default', fontFamily: 'serif', fontSize: '12px' },
  { theme: 'default', fontFamily: 'serif', fontSize: '24px' },
  { theme: 'dark', fontFamily: 'monospace', fontSize: '12px' },
  { theme: 'dark', fontFamily: 'monospace', fontSize: '24px' },
  { theme: 'base', fontFamily: 'sans-serif', fontSize: '12px' },
  { theme: 'base', fontFamily: 'sans-serif', fontSize: '24px' },
];
test.beforeEach(async ({ page, browser }, info) => {
  await page.goto('/'); await page.evaluate(() => window.pedigreeQualification.ready);
  if (info.project.metadata.presentationScale === 2) await page.evaluate(() => { document.body.style.zoom = '2'; });
  const environment = {
    project: info.project.name, browser: { engine: browser.browserType().name(), version: browser.version() },
    playwrightVersion, nodeVersion: process.version,
    system: { platform: os.platform(), release: os.release(), version: os.version(), arch: os.arch() },
    source: { sha: process.env.GITHUB_SHA ?? null, runId: process.env.GITHUB_RUN_ID ?? null, runAttempt: process.env.GITHUB_RUN_ATTEMPT ?? null },
    viewport: page.viewportSize(),
    observation: await page.evaluate(() => ({ userAgent: navigator.userAgent, devicePixelRatio,
      innerWidth, innerHeight, cssZoom: Number(getComputedStyle(document.body).zoom),
      visualViewport: visualViewport ? { width: visualViewport.width, height: visualViewport.height, scale: visualViewport.scale } : null })),
    scaleMechanism: 'CSS zoom; not native browser zoom', fontFileIdentity: 'not measured',
  };
  await info.attach('native-host-environment.json', { body: JSON.stringify(environment, null, 2), contentType: 'application/json' });
  expect(environment.browser.engine).toBe('chromium'); expect(environment.browser.version.length).toBeGreaterThan(0);
  expect(environment.viewport).toEqual(info.project.use.viewport);
  expect(environment.observation.devicePixelRatio).toBeGreaterThan(0);
  expect(environment.observation.cssZoom).toBe(info.project.metadata.presentationScale ?? 1);
});

async function platformFonts(page) {
  // Query direct text-bearing elements so CDP observes the TextNodes that actually
  // used each font. Generic CSS families alone cannot identify platform fallback.
  const selector = '#diagram-viewport > svg text > tspan, #diagram-viewport > svg text:not(:has(tspan))';
  const runs = await page.locator(selector).evaluateAll(elements => elements.map(element => {
    const style = getComputedStyle(element);
    return { svgId: element.closest('svg').id, text: element.textContent,
      cssFamily: style.fontFamily, cssSize: style.fontSize, cssWeight: style.fontWeight };
  }));
  const client = await page.context().newCDPSession(page);
  try {
    await client.send('DOM.enable'); await client.send('CSS.enable');
    const { root } = await client.send('DOM.getDocument');
    const { nodeIds } = await client.send('DOM.querySelectorAll', { nodeId: root.nodeId, selector });
    if (nodeIds.length !== runs.length) throw new Error('Platform-font and DOM text-run inventories differ');
    for (const [index, nodeId] of nodeIds.entries()) runs[index].fonts = (await client.send('CSS.getPlatformFontsForNode', { nodeId })).fonts;
    return runs;
  } finally { await client.detach(); }
}

function expectPlatformFonts(runs) {
  const nonempty = runs.filter(run => run.text.trim());
  expect(nonempty.length).toBeGreaterThan(0);
  for (const run of nonempty) expect(run.fonts.some(font => font.familyName && font.glyphCount > 0)).toBe(true);
}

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
    const overflow = []; const fonts = new Set(); const fontFamilies = new Set(); const colours = new Set();
    for (const person of svg.querySelectorAll('.pedigree-person')) {
      const glyph = person.querySelector('.pedigree-glyph').getBBox(); const centre = glyph.x + glyph.width / 2;
      for (const label of person.querySelectorAll('text.pedigree-label')) {
        const box = label.getBBox();
        if (box.x < centre - 101 || box.x + box.width > centre + 101) overflow.push(person.getAttribute('data-id'));
        const style = getComputedStyle(label);
        fonts.add(style.fontSize); fontFamilies.add(style.fontFamily); colours.add(style.fill);
      }
    }
    const probandMarkers = [...svg.querySelectorAll('.pedigree-person .pedigree-proband text')].map(marker => {
      const style = getComputedStyle(marker); colours.add(style.fill);
      return { personId: marker.closest('.pedigree-person').getAttribute('data-id'), text: marker.textContent,
        className: marker.getAttribute('class'), fontSize: style.fontSize, fontFamily: style.fontFamily,
        fontWeight: style.fontWeight };
    });
    const luminance = colour => {
      const rgb = colour.match(/[\d.]+/gu).slice(0, 3).map(Number).map(value => value / 255)
        .map(value => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4);
      return rgb[0] * 0.2126 + rgb[1] * 0.7152 + rgb[2] * 0.0722;
    };
    const background = luminance(getComputedStyle(svg.querySelector('.pedigree-background')).fill);
    const contrast = [...colours].map(colour => { const ink = luminance(colour); return (Math.max(ink, background) + 0.05) / (Math.min(ink, background) + 0.05); });
    const missingReferences = []; let referenceCount = 0;
    const ownIds = new Set([svg.id, ...[...svg.querySelectorAll('[id]')].map(element => element.id)]);
    for (const attribute of ['aria-labelledby', 'aria-describedby']) {
      if (!svg.getAttribute(attribute)?.trim()) missingReferences.push(`missing root ${attribute}`);
    }
    for (const element of [svg, ...svg.querySelectorAll('[aria-labelledby], [aria-describedby]')]) for (const attribute of ['aria-labelledby', 'aria-describedby'])
      for (const id of (element.getAttribute(attribute) ?? '').split(/\s+/u).filter(Boolean)) {
        referenceCount += 1; if (!ownIds.has(id)) missingReferences.push(id);
      }
    const bounds = svg.getBoundingClientRect();
    return { clipping, overflow, fonts: [...fonts], fontFamilies: [...fontFamilies], probandMarkers, contrast, missingReferences, referenceCount,
      cssZoom: Number(getComputedStyle(document.body).zoom),
      screenBounds: { x: bounds.x, y: bounds.y, width: bounds.width, height: bounds.height },
      renderedScale: { x: bounds.width / view.width, y: bounds.height / view.height },
      metadata: JSON.parse(svg.querySelector('.pedigree-source-metadata').textContent).source,
      ids: [...svg.querySelectorAll('.pedigree-person')].map(element => element.getAttribute('data-id')),
      text: svg.textContent, width: view.width, height: view.height };
  });
}

for (const profile of profiles) for (const topology of ['wide', 'consanguineous']) {
  test(`native ${topology} ${profile.theme} ${profile.fontFamily} ${profile.fontSize}: measured unclipped presentation`, async ({ page }, info) => {
    const source = generatedPedigreeSource(topology, E2_SEEDS[0]);
    const rendered = await mount(page, source, profile); const observed = await measure(page);
    observed.platformFonts = await platformFonts(page);
    await info.attach('native-presentation-measurements.json', { body: JSON.stringify(observed, null, 2), contentType: 'application/json' });
    await info.attach('native-presentation.svg', { body: await page.locator('#diagram-viewport').innerHTML(), contentType: 'image/svg+xml' });
    expect(rendered.warnings).toEqual([]); expect(observed.metadata).toEqual(rendered.document);
    expect(observed.ids.sort()).toEqual(rendered.document.persons.map(person => person.id).sort());
    expect(observed.clipping).toEqual([]); expect(observed.overflow).toEqual([]); expect(observed.missingReferences).toEqual([]);
    expect(observed.fonts).toEqual([profile.fontSize]);
    expect(observed.fontFamilies).toEqual([profile.fontFamily]);
    expect(observed.probandMarkers).toEqual(rendered.document.probandId ? [{
      personId: rendered.document.probandId, text: 'P', className: 'pedigree-proband-marker',
      fontSize: '14px', fontFamily: profile.fontFamily, fontWeight: '700',
    }] : []);
    expect(observed.referenceCount).toBeGreaterThanOrEqual(2);
    expect(observed.cssZoom).toBe(info.project.metadata.presentationScale ?? 1);
    for (const scale of Object.values(observed.renderedScale)) expect(Math.abs(scale - (info.project.metadata.presentationScale ?? 1))).toBeLessThanOrEqual(0.01);
    expectPlatformFonts(observed.platformFonts);
    expect(observed.contrast.length).toBeGreaterThan(0);
    for (const contrast of observed.contrast) expect(contrast).toBeGreaterThanOrEqual(4.5);
  });
}

test('two co-mounted native diagrams resolve their own accessible IDs without collisions', async ({ page }, info) => {
  const source = generatedPedigreeSource('multiple-unions', E2_SEEDS[0]);
  const result = await page.evaluate(async source => {
    const viewport = document.getElementById('diagram-viewport'); viewport.replaceChildren();
    const localMissing = []; const referenceCounts = [];
    for (const id of ['co-mounted-A', 'co-mounted-B']) {
      const result = await window.pedigreeQualification.renderNative(source, { theme: 'default' }, id);
      const parsed = new DOMParser().parseFromString(result.svg, 'image/svg+xml'); const svg = document.importNode(parsed.documentElement, true);
      const ownIds = new Set([svg.id, ...[...svg.querySelectorAll('[id]')].map(element => element.id)]);
      let referenceCount = 0;
      for (const attribute of ['aria-labelledby', 'aria-describedby']) {
        if (!svg.getAttribute(attribute)?.trim()) localMissing.push(`${id}: missing root ${attribute}`);
      }
      for (const element of [svg, ...svg.querySelectorAll('[aria-labelledby], [aria-describedby]')]) for (const attribute of ['aria-labelledby', 'aria-describedby'])
        for (const reference of (element.getAttribute(attribute) ?? '').split(/\s+/u).filter(Boolean)) {
          referenceCount += 1; if (!ownIds.has(reference)) localMissing.push(reference);
        }
      referenceCounts.push(referenceCount);
      viewport.appendChild(svg);
    }
    return { ids: [...viewport.querySelectorAll('[id]')].map(element => element.id), count: viewport.querySelectorAll(':scope > svg').length, localMissing, referenceCounts };
  }, source);
  result.platformFonts = await platformFonts(page);
  await info.attach('co-mounted-observations.json', { body: JSON.stringify(result, null, 2), contentType: 'application/json' });
  expect(result.count).toBe(2); expect(new Set(result.ids).size).toBe(result.ids.length); expect(result.localMissing).toEqual([]);
  expectPlatformFonts(result.platformFonts);
  expect(result.referenceCounts).toHaveLength(2);
  for (const count of result.referenceCounts) expect(count).toBeGreaterThanOrEqual(2);
});

test('print media retains DOM text, source metadata and intrinsic SVG bounds', async ({ page }, info) => {
  const source = generatedPedigreeSource('multiple-unions', E2_SEEDS[0]);
  await mount(page, source, profiles[4]); const screen = await measure(page);
  screen.platformFonts = await platformFonts(page);
  await page.emulateMedia({ media: 'print' }); const printed = await measure(page);
  printed.platformFonts = await platformFonts(page);
  await info.attach('print-emulation.json', { body: JSON.stringify({ screen, printed, scope: 'Intrinsic SVG geometry and DOM invariance under Chromium print media; the scrolling host is not qualified for visible print output, physical printing, PDF pagination or human usability' }, null, 2), contentType: 'application/json' });
  expect(printed.metadata).toEqual(screen.metadata); expect(printed.text).toBe(screen.text);
  expect(printed.clipping).toEqual([]); expect(printed.overflow).toEqual([]);
  expectPlatformFonts(screen.platformFonts); expectPlatformFonts(printed.platformFonts);
});
