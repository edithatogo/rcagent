import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';

const fixture = 'yorkshire.json';
// This generated fixture is required; absence must fail collection.
const view = JSON.parse(await readFile(new URL('../../examples/canonical/' + fixture, import.meta.url), 'utf8'));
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

// Common canonical tests discover this fixture and check actual geometry,
// local flowchart contrast, scrolling, screenshots and exact SVG re-import.
for (const theme of ['default', 'dark']) test('Yorkshire keeps complete taxonomy and source states in ' + theme, async ({ page }) => {
  expect(view.method).toBe('yorkshire');
  expect(view.profile).toBe('ycff-improvement-academy-checklist-1');
  expect(view.reading.placement_count).toBeGreaterThan(view.reading.classified_factor_count);
  expect(view.reading.unclassified_factor_ids.length).toBeGreaterThan(0);
  const actual = await page.evaluate(async ({ fixture, theme }) => {
    return window.canonicalQualification.renderFixture(fixture, theme);
  }, { fixture, theme });
  expect(actual).toEqual(view);
  const svg = page.locator('#diagram-viewport > svg');
  const visible = await svg.locator('.node').evaluateAll(nodes => nodes.map(node =>
    [...node.querySelectorAll('text')].map(text => {
      const spans = [...text.querySelectorAll('tspan')];
      return spans.length ? spans.map(span => span.textContent).join(' ') : text.textContent;
    }).join(' ')));
  const expected = view.reading.bindings.map(binding => normalise(binding.display_label)).sort();
  expect(visible.map(normalise).sort()).toEqual(expected);
  expect(JSON.parse(await svg.locator('desc[data-canonical-view]').textContent())).toEqual(view);
  await expect(page.locator('#source-declarations')).toHaveText(view.mermaid);
  await expect(page.locator('#reading-alternative')).toContainText(JSON.stringify(JSON.parse(view.reading_json), null, 2));
  for (const limitation of view.limitations) {
    await expect(page.locator('#reading-alternative')).toContainText(limitation);
  }
  for (let step = 0; step < 4; step++) await page.keyboard.press('Tab');
  await expect(page.locator('#diagram-viewport')).toBeFocused();
  await expect(page.locator('#diagram-viewport')).toHaveAccessibleName(/yorkshire.*diagram viewport/u);
  await page.keyboard.press('Tab');
  await expect(page.locator('#reading-details summary')).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.locator('#reading-alternative')).toBeVisible();
});
