import { attachRender } from '../helpers/attach-render.mjs';
import { test, expect } from '@playwright/test';
import { createHash } from 'node:crypto';
import { accimapQualificationFixtures } from '../accimap-qualification-fixtures.mjs';
import { parseDiagram } from '../../dist/parser.js';

const sha256 = value => createHash('sha256').update(value).digest('hex');

test.beforeEach(async ({ page, baseURL }, testInfo) => {
  await page.route('**/*', async route => {
    if (new URL(route.request().url()).origin !== new URL(baseURL).origin) throw new Error('Unexpected external request during synthetic AcciMap qualification');
    await route.continue();
  });
  await page.goto('/');
  await page.evaluate(() => window.mermaidQualification.ready);
  if (testInfo.project.name === 'chromium-css-zoom-200') {
    await page.evaluate(() => { document.documentElement.style.zoom = '2'; });
  }
});

async function geometry(svg) {
  return svg.evaluate(root => {
    const view = root.viewBox.baseVal;
    const inverse = root.getScreenCTM().inverse();
    const bounds = node => {
      const rect = node.getBBox();
      const matrix = inverse.multiply(node.getScreenCTM());
      const points = [[rect.x, rect.y], [rect.x + rect.width, rect.y], [rect.x, rect.y + rect.height], [rect.x + rect.width, rect.y + rect.height]].map(([x, y]) => new DOMPoint(x, y).matrixTransform(matrix));
      return [Math.min(...points.map(point => point.x)), Math.min(...points.map(point => point.y)), Math.max(...points.map(point => point.x)), Math.max(...points.map(point => point.y))];
    };
    const texts = [...root.querySelectorAll('text')].filter(node => node.textContent.trim()).map(node => ({
      text: node.textContent, box: bounds(node),
      fontSize: Number.parseFloat(getComputedStyle(node).fontSize),
      edge: node.closest('[data-edge-id]')?.getAttribute('data-edge-id') ?? null,
    }));
    const overlap = (a, b) => Math.min(a[2], b[2]) - Math.max(a[0], b[0]) > 2 && Math.min(a[3], b[3]) - Math.max(a[1], b[1]) > 2;
    const nodes = [...root.querySelectorAll('[data-node-id]')].map(node => ({ id: node.getAttribute('data-node-id'), box: bounds(node) }));
    const edgeOverNodes = texts.filter(text => text.edge).flatMap(text => nodes.filter(node => overlap(text.box, node.box)).map(node => ({ edge: text.edge, node: node.id })));
    const outside = texts.filter(({ box }) => !box.every(Number.isFinite) || box[0] < view.x - 2 || box[1] < view.y - 2 || box[2] > view.x + view.width + 2 || box[3] > view.y + view.height + 2);
    const collisions = [];
    for (let first = 0; first < texts.length; first++) for (let second = first + 1; second < texts.length; second++) {
      const a = texts[first].box; const b = texts[second].box;
      if (overlap(a, b)) collisions.push([texts[first].text, texts[second].text]);
    }
    return { viewBox: [view.x, view.y, view.width, view.height], displayWidth: root.getBoundingClientRect().width, texts, outside, collisions, edgeOverNodes, actualBrowserGeometry: true, geometryMocks: false };
  });
}

for (const fixture of accimapQualificationFixtures) for (const theme of ['default', 'dark']) {
  test(`AcciMap ${fixture.name}: ${theme} layout, reading alternative and exported SVG`, async ({ page, browser }, testInfo) => {
    const errors = []; page.on('pageerror', error => errors.push(error.message));
    const expected = parseDiagram(fixture.source, 'accimap');
    const rendered = await page.evaluate(({ name, source, theme }) => window.mermaidQualification.renderSource(name, source, theme), { ...fixture, theme });
    expect(rendered.model).toEqual(expected);
    expect(rendered.analysis).toEqual({});
    const svg = page.locator('#diagram-viewport > svg');
    await expect(svg).toHaveAttribute('role', 'graphics-document document');
    await expect(svg).toHaveAccessibleName(expected.accessibilityTitle);
    await expect(svg.locator('[data-node-id]')).toHaveCount(expected.nodes.length);
    await expect(svg.locator('[data-edge-id]')).toHaveCount(expected.edges.length);
    await expect(svg.locator('[data-level]')).toHaveCount(expected.options.levels.length);
    await expect(svg.locator('script,foreignObject,iframe,image,a')).toHaveCount(0);
    const original = await geometry(svg);
    const serialized = await svg.evaluate(node => new XMLSerializer().serializeToString(node));
    await testInfo.attach('geometry-and-source', { body: JSON.stringify({
      fixture: fixture.name, scope: fixture.scope, theme, browser: browser.browserType().name(), browserVersion: browser.version(),
      viewport: page.viewportSize(), presentation: testInfo.project.metadata, source_sha256: sha256(fixture.source), svg_sha256: sha256(serialized),
      nodeCount: expected.nodes.length, edgeCount: expected.edges.length, ...original,
    }, null, 2), contentType: 'application/json' });
    await attachRender(testInfo, 'rendered-svg', serialized, 'image/svg+xml');
    await attachRender(testInfo, 'viewport', await page.screenshot(), 'image/png');
    expect(original.outside, 'Measured labels must remain inside the canvas').toEqual([]);
    expect(original.collisions, 'Measured text must remain legible without label overlap').toEqual([]);
    expect(original.edgeOverNodes, 'Relationship labels must not cover nodes').toEqual([]);
    expect(Math.min(...original.texts.map(text => text.fontSize))).toBeGreaterThanOrEqual(14);
    expect(original.displayWidth).toBeGreaterThanOrEqual(original.viewBox[2] - 1);
    if (testInfo.project.name === 'chromium-css-zoom-200') expect(original.displayWidth).toBeGreaterThanOrEqual(original.viewBox[2] * 2 - 1);
    await expect(page.locator('#source-declarations')).toHaveText(fixture.source);
    expect(await page.locator('#reading-alternative').textContent()).toContain(JSON.stringify(expected, null, 2));
    const viewport = page.locator('#diagram-viewport');
    await viewport.focus();
    await expect(viewport).toHaveAccessibleName(/diagram viewport/u);
    await expect(viewport).toHaveCSS('outline-style', 'solid');
    const width = await viewport.evaluate(node => ({ viewport: node.clientWidth, content: node.scrollWidth, page: document.documentElement.scrollWidth, available: document.documentElement.clientWidth }));
    expect(width.content).toBeGreaterThan(width.viewport);
    expect(width.page).toBeLessThanOrEqual(width.available + 1);
    await page.keyboard.press('ArrowRight');
    await expect.poll(() => viewport.evaluate(node => node.scrollLeft)).toBeGreaterThan(0);
    await page.keyboard.press('Tab');
    await expect(page.locator('#reading-details summary')).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(page.locator('#reading-alternative')).toBeVisible();
    // Round-trip the actual exported SVG through XML, using the same host and fonts.
    // This is export fidelity in this browser, not qualification of an external client.
    const exportedMetadata = await page.evaluate(serialized => {
      const document = new DOMParser().parseFromString(serialized, 'image/svg+xml');
      if (document.querySelector('parsererror')) throw new Error('Export is not well-formed SVG');
      const root = window.document.importNode(document.documentElement, true);
      window.document.getElementById('diagram-viewport').replaceChildren(root);
      return JSON.parse(root.querySelector('desc[data-source-metadata="true"]').textContent);
    }, serialized);
    await page.evaluate(() => document.fonts.ready);
    expect(exportedMetadata).toEqual({ kind: 'accimap', source: expected, analysis: {} });
    const reimported = await geometry(svg);
    expect(reimported.viewBox).toEqual(original.viewBox);
    expect(reimported.texts).toEqual(original.texts);
    await expect(svg).toHaveAccessibleName(expected.accessibilityTitle);
    expect(errors).toEqual([]);
  });
}
