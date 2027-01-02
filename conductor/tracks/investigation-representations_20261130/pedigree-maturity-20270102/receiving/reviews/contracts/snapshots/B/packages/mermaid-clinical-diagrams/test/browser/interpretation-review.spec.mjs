import { readFileSync } from 'node:fs';
import { test, expect } from '@playwright/test';

const instrument = JSON.parse(readFileSync(new URL('../../qualification/interpretation-cases.json', import.meta.url), 'utf8'));
const expectedCases = ['uncertainty-and-roles', 'multiple-births', 'adoption-and-support', 'assisted-reproduction',
  'pregnancy-outcomes', 'condition-observations', 'dates-and-history', 'alternative-parentage'];
expect(instrument.cases.map(item => item.id)).toEqual(expectedCases);

test.beforeEach(async ({ page }, info) => {
  await page.goto('/');
  await page.evaluate(() => window.pedigreeQualification.ready);
  if (info.project.metadata.presentationScale === 2) await page.evaluate(() => { document.body.style.zoom = '2'; });
});

// These are browser geometry observations, never a clinical interpretation score.
for (const item of instrument.cases) for (const theme of ['default', 'dark']) {
  test(`review case ${item.id} / ${theme}: complete, unclipped native SVG`, async ({ page }, info) => {
    const rendered = await page.evaluate(([name, source, selectedTheme]) =>
      window.pedigreeQualification.renderSource(name, source, selectedTheme), [item.id, item.source, theme]);
    expect(rendered.diagramType).toBe('rcagent-pedigree');
    expect(rendered.warnings).toEqual([]);
    const observation = await page.evaluate(() => {
      const svg = document.querySelector('#diagram-viewport > svg');
      const view = svg.viewBox.baseVal;
      const clipping = [];
      for (const node of svg.querySelectorAll('text, path, rect, circle, polygon, polyline, line')) {
        const box = node.getBBox();
        if (box.x < view.x - 1 || box.y < view.y - 1 || box.x + box.width > view.x + view.width + 1 || box.y + box.height > view.y + view.height + 1)
          clipping.push({ tag: node.localName, id: node.getAttribute('data-id') });
      }
      const glyphs = [...svg.querySelectorAll('.pedigree-person')].map(group => {
        const box = group.querySelector('.pedigree-glyph').getBBox();
        return { id: group.getAttribute('data-id'), x: box.x, y: box.y, width: box.width, height: box.height };
      });
      return { clipping, glyphs, metadata: JSON.parse(svg.querySelector('desc.pedigree-source-metadata').textContent),
        reading: document.getElementById('reading-alternative').textContent,
        pageFits: document.documentElement.scrollWidth <= window.innerWidth + 1,
        role: svg.getAttribute('role'), title: svg.querySelector('title')?.textContent };
    });
    expect(observation.clipping).toEqual([]);
    expect(observation.pageFits).toBe(true);
    expect(observation.role).toBe('img');
    expect(observation.title).toBeTruthy();
    expect(observation.metadata.source).toEqual(rendered.document);
    expect(observation.metadata.clinicalQualification).toBe('not-established');
    expect(observation.reading).toContain(JSON.stringify(rendered.document, null, 2));
    expect(observation.glyphs.map(glyph => glyph.id).sort()).toEqual(rendered.document.persons.map(person => person.id).sort());
    for (let i = 0; i < observation.glyphs.length; i += 1) {
      const a = observation.glyphs[i];
      expect(a.width).toBeGreaterThan(0); expect(a.height).toBeGreaterThan(0);
      for (const b of observation.glyphs.slice(i + 1))
        expect(a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height,
          `${a.id} and ${b.id} overlap`).toBe(false);
    }
    await info.attach(`${item.id}-${theme}-geometry.json`, { body: JSON.stringify(observation, null, 2), contentType: 'application/json' });
  });
}
