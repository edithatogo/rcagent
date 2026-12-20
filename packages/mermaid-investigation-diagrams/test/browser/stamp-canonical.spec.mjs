import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';
import { wrappedTextMatches } from '../helpers/wrapped-text.mjs';

const definitions = [['stamp_structure.json', 'STAMP'], ['stamp_cast.json', 'CAST'], ['stamp_stpa.json', 'STPA'], ['stamp_context_states.json', 'STPA']];
const fixtures = await Promise.all(definitions.map(async ([filename, mode]) => ({
  filename, mode, view: JSON.parse(await readFile(new URL('../../examples/canonical/' + filename, import.meta.url), 'utf8')),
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
// The common canonical lane supplies genuine geometry, contrast, clipping,
// collision, narrow/zoom overflow and export/re-import checks for these fixtures.
for (const { filename, mode, view } of fixtures) for (const theme of ['default', 'dark']) {
  test(filename + ' preserves complete control/evidence context in ' + theme, async ({ page }) => {
    expect(view.method).toBe('stamp');
    expect(view.profile).toBe('mit-control-worksheet-1');
    expect(view.reading.mode).toBe(mode);
    if (filename === 'stamp_context_states.json') {
      expect(view.reading.worksheet.scenarios).toEqual([]);
      const context = view.reading.render_model.nodes.find(node => node.type === 'unsafe_action').attributes.context;
      for (const literal of ['withdrawn: true', 'review_state: withdrawn', 'source screening_state: excluded',
        'source late: true', 'declared contradicts: st-ctx -> st-alt']) expect(context).toContain(literal);
    }
    const actual = await page.evaluate(async ({ filename, theme }) =>
      window.canonicalQualification.renderFixture(filename, theme), { filename, theme });
    expect(actual).toEqual(view);
    const svg = page.locator('#diagram-viewport > svg');
    await expect(svg.locator('[data-node-id]')).toHaveCount(view.reading.bindings.length);
    for (const binding of view.reading.bindings) {
      const item = svg.locator('[data-node-id="' + binding.id + '"]');
      await expect(item).toHaveCount(1);
      expect(wrappedTextMatches(await item.locator('text').nth(1).locator('tspan').allTextContents(), binding.display_label)).toBe(true);
      expect(await item.getAttribute('aria-label')).toContain(binding.display_label);
      await expect(item).toHaveAttribute('data-node-type', binding.kind);
      const node = view.reading.render_model.nodes.find(node => node.id === binding.id);
      const blocks = await item.locator('text').evaluateAll(texts => texts.map(text => [...text.querySelectorAll('tspan')].map(span => span.textContent)));
      if (typeof node.attributes.context === 'string') {
        expect(blocks.some(lines => wrappedTextMatches(lines, 'Context: ' + node.attributes.context))).toBe(true);
        expect(await item.getAttribute('aria-label')).toContain(JSON.stringify(node.attributes.context));
      }
      if (typeof node.attributes.UCAcategory === 'string') {
        const category = (mode === 'CAST' ? 'Supplied legacy category: ' : 'Supplied UCA category: ') + node.attributes.UCAcategory;
        expect(blocks.some(lines => wrappedTextMatches(lines, category))).toBe(true);
      }
      if (mode === 'CAST' && binding.kind === 'unsafe_action') {
        expect(wrappedTextMatches(blocks[0], '[supplied control contribution] ' + binding.id)).toBe(true);
        expect(await item.getAttribute('aria-label')).toContain('[supplied control contribution]');
        expect(await item.locator('title').textContent()).toContain('[supplied control contribution]');
        expect(await item.getAttribute('aria-label')).not.toContain('[unsafe_action]');
      }
    }
    await expect(svg.locator('[data-edge-id]')).toHaveCount(view.reading.relationships.length);
    for (const edge of view.reading.relationships) {
      const item = svg.locator('[data-edge-id="' + edge.id + '"]');
      await expect(item).toHaveAttribute('data-from', edge.from_id);
      await expect(item).toHaveAttribute('data-to', edge.to_id);
      await expect(item).toHaveAttribute('data-control-kind', edge.kind);
      const displayKind = mode === 'CAST' && edge.kind === 'unsafe_action' ? 'control contribution' : edge.kind;
      const expected = '[' + edge.id + '] ' + edge.meaning + ' | kind: ' + displayKind + ' | status: ' + edge.status;
      expect(wrappedTextMatches(await item.locator('text.edge-label tspan').allTextContents(), expected)).toBe(true);
      expect(await item.getAttribute('aria-label')).toContain(edge.meaning);
      if (mode === 'CAST' && edge.kind === 'unsafe_action') {
        expect(edge.meaning.startsWith('Supplied control-contribution relationship')).toBe(true);
        expect(await item.getAttribute('aria-label')).toContain('kind: "control contribution"');
        expect(await item.locator('title').textContent()).toContain('kind: "control contribution"');
        expect(await item.getAttribute('aria-label')).not.toContain('kind: "unsafe_action"');
      }
    }
    expect((await visibleText(svg)).map(normalise).join(' ')).toContain(
      mode === 'CAST' ? 'Supplied control contributions' : 'Unsafe control actions');
    expect(JSON.parse(await svg.locator('desc[data-canonical-view]').textContent())).toEqual(view);
    await expect(page.locator('#source-declarations')).toHaveText(view.mermaid);
    await expect(page.locator('#reading-alternative')).toContainText(JSON.stringify(JSON.parse(view.reading_json), null, 2));
    for (const limitation of view.limitations) await expect(page.locator('#reading-alternative')).toContainText(limitation);
    for (let step = 0; step < 4; step++) await page.keyboard.press('Tab');
    await expect(page.locator('#diagram-viewport')).toBeFocused();
    await expect(page.locator('#diagram-viewport')).toHaveAccessibleName(/stamp.*diagram viewport/u);
    await page.keyboard.press('Tab');
    await expect(page.locator('#reading-details summary')).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(page.locator('#reading-alternative')).toBeVisible();
  });
}
