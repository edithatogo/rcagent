import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';

const definitions = [
  ['seips_2006.json', 'seips-2006-subset-1', 'extension'],
  ['seips_2_0.json', 'seips-2.0-2013-1', 'flowchart'],
  ['seips_3_0.json', 'seips-3.0-2020-1', 'flowchart'],
];
const fixtures = await Promise.all(definitions.map(async ([filename, profile, kind]) => ({
  filename, profile, kind,
  view: JSON.parse(await readFile(new URL('../../examples/canonical/' + filename, import.meta.url), 'utf8')),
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

// The common canonical browser lane additionally checks real SVG geometry,
// clipping, collisions, local text contrast, viewport overflow and SVG re-import.
for (const { filename, profile, kind, view } of fixtures) for (const theme of ['default', 'dark']) {
  test(filename + ' preserves all visible source and relationship context in ' + theme, async ({ page }) => {
    expect(view.method).toBe('seips');
    expect(view.profile).toBe(profile);
    const actual = await page.evaluate(async ({ filename, theme }) =>
      window.canonicalQualification.renderFixture(filename, theme), { filename, theme });
    expect(actual).toEqual(view);
    const svg = page.locator('#diagram-viewport > svg');
    if (kind === 'flowchart') {
      const labels = (await visibleText(svg.locator('.node'))).map(normalise).sort();
      expect(labels).toEqual(view.reading.bindings.map(binding => normalise(binding.display_label)).sort());
      const edges = (await visibleText(svg.locator('.edgeLabel text'))).map(normalise).sort();
      expect(edges).toEqual(view.reading.relationships.map(edge => normalise(edge.meaning)).sort());
    } else {
      await expect(svg.locator('[data-node-id]')).toHaveCount(view.reading.bindings.length);
      for (const binding of view.reading.bindings) {
        const node = svg.locator('[data-node-id="' + binding.id + '"]');
        await expect(node).toHaveCount(1);
        // Renderer type/id/status lines are additional to the complete supplied label.
        expect((await visibleText(node)).map(normalise).join(' ')).toContain(normalise(binding.display_label));
      }
      await expect(svg.locator('[data-edge-id]')).toHaveCount(view.reading.relationships.length);
      for (const [index, edge] of view.reading.relationships.entries()) {
        const rendered = svg.locator('[data-edge-id="e' + index + '"]');
        await expect(rendered).toHaveAttribute('data-from', edge.from_id);
        await expect(rendered).toHaveAttribute('data-to', edge.to_id);
        await expect(rendered).toHaveAttribute('data-relationship-kind', edge.kind);
        expect((await visibleText(rendered)).map(normalise).join(' ')).toContain(normalise(edge.meaning));
      }
    }
    expect(JSON.parse(await svg.locator('desc[data-canonical-view]').textContent())).toEqual(view);
    await expect(page.locator('#source-declarations')).toHaveText(view.mermaid);
    await expect(page.locator('#reading-alternative')).toContainText(JSON.stringify(JSON.parse(view.reading_json), null, 2));
    for (const limitation of view.limitations) await expect(page.locator('#reading-alternative')).toContainText(limitation);
    for (let step = 0; step < 4; step++) await page.keyboard.press('Tab');
    await expect(page.locator('#diagram-viewport')).toBeFocused();
    await expect(page.locator('#diagram-viewport')).toHaveAccessibleName(/seips.*diagram viewport/u);
    await page.keyboard.press('Tab');
    await expect(page.locator('#reading-details summary')).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(page.locator('#reading-alternative')).toBeVisible();
  });
}
