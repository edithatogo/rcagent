import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';

const fixtures = await Promise.all(['timeline_partial_order.json', 'timeline_uncertainty.json', 'timeline_inconsistent.json',
  'decision_time.json', 'decision_time_empty.json'].map(async filename => ({
  filename, view: JSON.parse(await readFile(new URL('../../examples/canonical/' + filename, import.meta.url), 'utf8')),
})));
const normalise = value => value.replace(/\s+/gu, ' ').trim();
const hiddenMarkers = ['Later test result confirms an adverse outcome.', 'late-time', 'late-record', 'late-a', 'early-b',
  'Internal note intentionally not included.'];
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
// Existing common canonical tests use genuine browser geometry, local contrast,
// narrow/zoom overflow and exported SVG re-import for every required fixture.
for (const { filename, view } of fixtures) for (const theme of ['default', 'dark']) {
  test(filename + ' retains complete source-linked temporal labels in ' + theme, async ({ page }) => {
    const actual = await page.evaluate(async ({ filename, theme }) =>
      window.canonicalQualification.renderFixture(filename, theme), { filename, theme });
    expect(actual).toEqual(view);
    const svg = page.locator('#diagram-viewport > svg');
    await expect(svg.locator('.node')).toHaveCount(view.reading.bindings.length);
    expect((await visibleText(svg.locator('.node'))).map(normalise).sort())
      .toEqual(view.reading.bindings.map(b => normalise(b.display_label)).sort());
    expect((await visibleText(svg.locator('.edgeLabel text'))).map(normalise).sort())
      .toEqual(view.reading.relationships.map(e => normalise(e.meaning)).sort());
    expect(JSON.parse(await svg.locator('desc[data-canonical-view]').textContent())).toEqual(view);
    await expect(page.locator('#source-declarations')).toHaveText(view.mermaid);
    await expect(page.locator('#reading-alternative')).toContainText(JSON.stringify(JSON.parse(view.reading_json), null, 2));
    for (const limitation of view.limitations) await expect(page.locator('#reading-alternative')).toContainText(limitation);
    if (view.method === 'decision_time') {
      const surfaces = [
        await page.content(),
        await svg.evaluate(element => element.outerHTML),
        await page.locator('#source-declarations').textContent(),
        await page.locator('#reading-alternative').textContent(),
      ];
      for (const marker of hiddenMarkers) for (const surface of surfaces) expect(surface).not.toContain(marker);
    }
    if (filename === 'decision_time_empty.json') {
      expect(view.reading.verified_observation.event_count).toBe(0);
      expect(view.reading.bindings[0].kind).toBe('status');
      expect(normalise((await visibleText(svg.locator('.node')))[0]))
        .toContain('No event assertions admitted to this view.');
    }
    for (let step = 0; step < 4; step++) await page.keyboard.press('Tab');
    await expect(page.locator('#diagram-viewport')).toBeFocused();
    await expect(page.locator('#diagram-viewport')).toHaveAccessibleName(view.method + ' — diagram viewport');
    await page.keyboard.press('Tab');
    await expect(page.locator('#reading-details summary')).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(page.locator('#reading-alternative')).toBeVisible();
  });
}
