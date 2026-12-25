import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';

const fixtures = await Promise.all(['bowtie_clinical.json', 'bowtie_sre.json'].map(async filename => ({
  filename, view: JSON.parse(await readFile(new URL('../../examples/canonical/' + filename, import.meta.url), 'utf8')),
})));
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
// The common canonical lane enforces actual geometry, local contrast, clipping,
// collisions, narrow/zoom overflow, accessible reading and exported SVG re-import.
for (const { filename, view } of fixtures) for (const theme of ['default', 'dark']) {
  test(filename + ' preserves complete attributed Bow-Tie roles and escalation in ' + theme, async ({ page }) => {
    expect(view.method).toBe('bowtie');
    expect(view.profile).toBe('caa-bowtie-elements-1');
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
    for (let step = 0; step < 4; step++) await page.keyboard.press('Tab');
    await expect(page.locator('#diagram-viewport')).toBeFocused();
    await expect(page.locator('#diagram-viewport')).toHaveAccessibleName(/bowtie.*diagram viewport/u);
    await page.keyboard.press('Tab');
    await expect(page.locator('#reading-details summary')).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(page.locator('#reading-alternative')).toBeVisible();
  });
}
