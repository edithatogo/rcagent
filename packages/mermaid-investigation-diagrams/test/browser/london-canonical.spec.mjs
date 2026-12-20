import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';

const filename = 'london_2024.json';
// Required actual producer output: absence fails collection.
const view = JSON.parse(await readFile(new URL('../../examples/canonical/' + filename, import.meta.url), 'utf8'));
const normalise = value => value.replace(/\s+/gu, ' ').trim();

test.beforeEach(async ({ page, baseURL }, testInfo) => {
  await page.route('**/*', async route => {
    if (new URL(route.request().url()).origin !== new URL(baseURL).origin) throw new Error('Unexpected external request');
    await route.continue();
  });
  await page.goto('/');
  await page.evaluate(() => window.mermaidQualification.ready);
  await page.evaluate(() => window.canonicalQualification.ready);
  if (testInfo.project.name === 'chromium-css-zoom-200') {
    await page.evaluate(() => { document.documentElement.style.zoom = '2'; });
  }
});

async function visibleText(locator) {
  return locator.evaluateAll(elements => elements.map(element => {
    const texts = element.matches('text') ? [element] : [...element.querySelectorAll('text')];
    return texts.map(text => {
      const spans = [...text.querySelectorAll('tspan')];
      return spans.length ? spans.map(span => span.textContent).join(' ') : text.textContent;
    }).join(' ');
  }));
}

// The common canonical lane separately measures actual geometry, local contrast,
// clipping, text collisions, viewport overflow and exact exported SVG re-import.
for (const theme of ['default', 'dark']) test('London Protocol preserves complete classification context in ' + theme, async ({ page }) => {
  expect(view.method).toBe('london_protocol');
  expect(view.profile).toBe('london-protocol-2024-accounts-1');
  expect(view.reading.bindings.filter(binding => binding.kind === 'category')).toHaveLength(8);
  const actual = await page.evaluate(async ({ filename, theme }) =>
    window.canonicalQualification.renderFixture(filename, theme), { filename, theme });
  expect(actual).toEqual(view);
  const svg = page.locator('#diagram-viewport > svg');
  expect((await visibleText(svg.locator('.node'))).map(normalise).sort()).toEqual(
    view.reading.bindings.map(binding => normalise(binding.display_label)).sort());
  expect((await visibleText(svg.locator('.edgeLabel text'))).map(normalise).sort()).toEqual(
    view.reading.relationships.map(edge => normalise(edge.meaning)).sort());
  expect(JSON.parse(await svg.locator('desc[data-canonical-view]').textContent())).toEqual(view);
  await expect(page.locator('#source-declarations')).toHaveText(view.mermaid);
  await expect(page.locator('#reading-alternative')).toContainText(JSON.stringify(JSON.parse(view.reading_json), null, 2));
  for (const limitation of view.limitations) await expect(page.locator('#reading-alternative')).toContainText(limitation);
  for (let step = 0; step < 4; step++) await page.keyboard.press('Tab');
  await expect(page.locator('#diagram-viewport')).toBeFocused();
  await expect(page.locator('#diagram-viewport')).toHaveAccessibleName(/london_protocol.*diagram viewport/u);
  await page.keyboard.press('Tab');
  await expect(page.locator('#reading-details summary')).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.locator('#reading-alternative')).toBeVisible();
});
