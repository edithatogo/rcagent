import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';

const directory = new URL('../../examples/canonical/', import.meta.url);
const fixtures = [
  ['eventtree_structure.json', 'eventtree'],
  ['causalloop_hypothesis.json', 'causalloop'],
  ['fram_coupling.json', 'fram'],
  ['fmea_worksheet.json', 'fmea'],
  ['xmrchart_monitoring.json', 'xmrchart'],
  ['domainstorytelling_narrative.json', 'domainstorytelling'],
  ['eventmodeling_chronology.json', 'eventmodeling'],
  ['bpmn_review_process.json', 'bpmn'],
  ['cynefin_sensemaking.json', 'cynefin'],
  ['review_routes.json', 'review_routes'],
  ['participation_disclosure.json', 'participation'],
  ['organisational_learning.json', 'organisational_learning'],
  ['decision_display.json', 'decision_display'],
];

test.beforeEach(async ({ page, baseURL }, testInfo) => {
  await page.route('**/*', async route => {
    if (new URL(route.request().url()).origin !== new URL(baseURL).origin) {
      throw new Error('Unexpected external request');
    }
    await route.continue();
  });
  await page.goto('/');
  await page.evaluate(() => window.mermaidQualification.ready);
  await page.evaluate(() => window.canonicalQualification.ready);
  if (testInfo.project.name === 'chromium-css-zoom-200') {
    await page.evaluate(() => { document.documentElement.style.zoom = '2'; });
  }
});

for (const [filename, method] of fixtures) {
  test(`${filename} renders safely with complete reading and keyboard access`, async ({ page }) => {
    const view = JSON.parse(await readFile(new URL(filename, directory), 'utf8'));
    const returned = await page.evaluate(
      async ({ filename, theme }) => window.canonicalQualification.renderFixture(filename, theme),
      { filename, theme: 'default' },
    );
    expect(returned).toEqual(view);
    const svg = page.locator('#diagram-viewport > svg');
    await expect(svg).toHaveAccessibleName(/\S/u);
    await expect(svg).toHaveAttribute('role', 'graphics-document document');
    await expect(svg.locator('script,foreignObject,image,a')).toHaveCount(0);
    expect(JSON.parse(await svg.locator('desc[data-canonical-view]').textContent())).toEqual(view);
    await expect(page.locator('#source-declarations')).toHaveText(view.mermaid);
    await page.locator('#reading-details summary').click();
    await expect(page.locator('#reading-alternative')).toContainText(
      JSON.stringify(JSON.parse(view.reading_json), null, 2),
    );
    for (const limitation of view.limitations) {
      await expect(page.locator('#reading-alternative')).toContainText(limitation);
    }
    const viewport = page.getByRole('region', { name: `${method} — diagram viewport` });
    await viewport.focus();
    await expect(viewport).toBeFocused();
    await page.keyboard.press('Tab');
    await expect(page.locator('#reading-details summary')).toBeFocused();
  });
}
