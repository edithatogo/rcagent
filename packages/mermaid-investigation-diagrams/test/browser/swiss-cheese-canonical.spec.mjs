import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';

const fixtures = await Promise.all([
  ['swiss_cheese.json', 'extension'], ['swiss_cheese_flowchart.json', 'flowchart'],
].map(async ([filename, kind]) => ({ filename, kind,
  view: JSON.parse(await readFile(new URL('../../examples/canonical/' + filename, import.meta.url), 'utf8')),
})));
const compact = value => value.replace(/\s/gu, '');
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

// Common canonical tests independently enforce actual geometry, contrast,
// clipping, collisions, narrow/zoom overflow and serialized SVG re-import.
for (const { filename, kind, view } of fixtures) for (const theme of ['default', 'dark']) {
  test(filename + ' retains complete source context and explicit gap/link semantics in ' + theme, async ({ page }) => {
    expect(view.method).toBe('swiss_cheese');
    expect(view.profile).toBe('reason-2000-defence-layers-1');
    const actual = await page.evaluate(async ({ filename, theme }) =>
      window.canonicalQualification.renderFixture(filename, theme), { filename, theme });
    expect(actual).toEqual(view);
    const svg = page.locator('#diagram-viewport > svg');
    if (kind === 'flowchart') {
      expect((await visibleText(svg.locator('.node'))).map(normalise).sort())
        .toEqual(view.reading.bindings.map(b => normalise(b.display_label)).sort());
      expect((await visibleText(svg.locator('.edgeLabel text'))).map(normalise).sort())
        .toEqual(view.reading.relationships.map(e => normalise(e.meaning)).sort());
    } else {
      await expect(svg.locator('[data-node-id]')).toHaveCount(5);
      const nodes = new Map(view.reading.bindings.map(b => [b.id, b]));
      for (const binding of view.reading.bindings) {
        const node = svg.locator('[data-node-id="' + binding.id + '"]');
        expect(await node.getAttribute('aria-label')).toContain(binding.display_label);
        expect(compact((await visibleText(node)).join(' '))).toContain(compact(binding.display_label));
        await expect(node).toHaveAttribute('data-order', String(binding.order));
        expect(await node.getAttribute('data-gap-position')).toBe(binding.gap === null ? null : String(binding.gap));
        expect(await node.locator('[data-symbol="defence-layer"]').getAttribute('stroke-dasharray')).toBe(binding.gap === null ? '6 5' : null);
        if (binding.gap === null) {
          const contrast = await node.evaluate(element => {
            const marker = [...element.querySelectorAll('text')].find(text => text.textContent === '?');
            const plate = element.querySelector('[data-symbol="defence-layer"]');
            if (!marker || !plate) throw new Error('Unknown geometry marker or plate missing');
            const luminance = colour => {
              const match = colour.match(/^rgba?\((\d+)[, ]+(\d+)[, ]+(\d+)/u);
              if (!match) throw new Error('Expected computed RGB colour');
              return match.slice(1).map(Number).map(c => c / 255).map(c => c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4)
                .reduce((sum, c, i) => sum + c * [.2126, .7152, .0722][i], 0);
            };
            const a = luminance(getComputedStyle(marker).fill);
            const b = luminance(getComputedStyle(plate).fill);
            return (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
          });
          expect(contrast).toBeGreaterThanOrEqual(4.5);
        }
      }
      await expect(svg.locator('[data-edge-id]')).toHaveCount(8);
      for (const edge of view.reading.relationships) {
        const element = svg.locator('[data-edge-id="' + edge.id + '"]');
        await expect(element).toHaveAttribute('data-from', edge.from_id);
        await expect(element).toHaveAttribute('data-to', edge.to_id);
        await expect(element).toHaveAttribute('data-relationship-kind', edge.kind);
        const alignment = edge.kind === 'sequence' ? 'not-applicable' :
          nodes.get(edge.from_id).gap === null || nodes.get(edge.to_id).gap === null ? 'unknown' : 'supplied-positions';
        await expect(element).toHaveAttribute('data-gap-alignment', alignment);
        expect(compact((await visibleText(element)).join(' '))).toContain(compact(edge.meaning));
      }
    }
    expect(JSON.parse(await svg.locator('desc[data-canonical-view]').textContent())).toEqual(view);
    await expect(page.locator('#source-declarations')).toHaveText(view.mermaid);
    await expect(page.locator('#reading-alternative')).toContainText(JSON.stringify(JSON.parse(view.reading_json), null, 2));
    for (const limitation of view.limitations) await expect(page.locator('#reading-alternative')).toContainText(limitation);
    for (let step = 0; step < 4; step++) await page.keyboard.press('Tab');
    await expect(page.locator('#diagram-viewport')).toBeFocused();
    await expect(page.locator('#diagram-viewport')).toHaveAccessibleName(/swiss_cheese.*diagram viewport/u);
    await page.keyboard.press('Tab');
    await expect(page.locator('#reading-details summary')).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(page.locator('#reading-alternative')).toBeVisible();
  });
}
