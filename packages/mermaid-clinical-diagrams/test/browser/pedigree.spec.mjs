import { test, expect } from '@playwright/test';
import { readdirSync } from 'node:fs';

const names = readdirSync(new URL('../../examples/', import.meta.url)).filter(name => name.endsWith('.mmd')).sort();
if (names.length < 4) throw new Error('At least four distinct checked-in pedigree examples must be qualified');

const semanticSource = `pedigree-beta
data synthetic
title "Independent geometry case"
accTitle "Four supplied people and explicit roles"
source S "Original synthetic report"
shade "Condition A"
person A "[Person A]" symbol=square life=deceased source=S
person B "[Person B]" symbol=circle source=S
person C "[Person C]" symbol=diamond birthOrder=1 source=S
person D "[Person D]" symbol=square birthOrder=2 source=S
union U A B certainty=reported consanguinity=present source=S
parent AC A -> C certainty=reported union=U source=S
parent BC B -> C certainty=reported union=U source=S
parent AD A -> D certainty=reported union=U source=S
parent BD B -> D certainty=reported union=U source=S
finding FC C "Condition A" status=present source=S
finding FD D "Condition A" status=absent source=S
proband C
consultand D`;

test.beforeEach(async ({ page }, info) => {
  await page.goto('/');
  await page.evaluate(() => window.pedigreeQualification.ready);
  if (info.project.metadata.presentationScale === 2) await page.evaluate(() => { document.body.style.zoom = '2'; });
});

for (const name of names) for (const theme of ['default', 'dark']) {
  test(`${name} / ${theme}: real SVG, measured glyphs, complete metadata and reading alternative`, async ({ page }, info) => {
    const result = await page.evaluate(([fixture, selectedTheme]) => window.pedigreeQualification.renderFixture(fixture, selectedTheme), [name, theme]);
    expect(result.diagramType).toBe('rcagent-pedigree');
    expect(result.warnings).toEqual([]);
    const observations = await page.evaluate(() => {
      const svg = document.querySelector('#diagram-viewport > svg');
      const box = svg.viewBox.baseVal;
      const groups = Array.from(svg.querySelectorAll('.pedigree-person'));
      const textOverflow = [];
      const glyphs = groups.map(group => {
        const glyph = group.querySelector('.pedigree-glyph');
        if (!glyph) throw new Error('A supplied person is missing its glyph');
        const b = glyph.getBBox();
        const centre = b.x + b.width / 2;
        for (const text of group.querySelectorAll('text')) {
          const label = text.getBBox();
          if (label.x < centre - 101 || label.x + label.width > centre + 101) textOverflow.push(group.getAttribute('data-id'));
        }
        return { id: group.getAttribute('data-id'), x: b.x, y: b.y, width: b.width, height: b.height };
      });
      const clipping = [];
      for (const node of svg.querySelectorAll('text, path, rect, circle, polygon, polyline, line')) {
        const b = node.getBBox();
        if (b.x < box.x - 1 || b.y < box.y - 1 || b.x + b.width > box.x + box.width + 1 || b.y + b.height > box.y + box.height + 1) {
          clipping.push({ tag: node.localName, id: node.getAttribute('data-id'), x: b.x, y: b.y, width: b.width, height: b.height });
        }
      }
      return {
        metadata: JSON.parse(svg.querySelector('desc.pedigree-source-metadata').textContent).source, glyphs, clipping, textOverflow,
        title: svg.querySelector('title')?.textContent, role: svg.getAttribute('role'),
        labelledBy: svg.getAttribute('aria-labelledby'), describedBy: svg.getAttribute('aria-describedby'),
        pageFits: document.documentElement.scrollWidth <= window.innerWidth + 1,
        alternative: document.getElementById('reading-alternative').textContent,
        unionIds: [...svg.querySelectorAll('.pedigree-union')].map(node => node.getAttribute('data-id')),
        parentageIds: [...svg.querySelectorAll('.pedigree-parentage')].map(node => node.getAttribute('data-id')),
      };
    });
    expect(observations.metadata).toEqual(result.document);
    expect(observations.glyphs.map(g => g.id).sort()).toEqual(result.document.persons.map(p => p.id).sort());
    expect(observations.unionIds.sort()).toEqual(result.document.unions.map(p => p.id).sort());
    expect(observations.parentageIds.sort()).toEqual(result.document.parentages.map(p => p.id).sort());
    expect(observations.role).toBe('img');
    expect(observations.title).toBeTruthy(); expect(observations.labelledBy).toBeTruthy(); expect(observations.describedBy).toBeTruthy();
    expect(observations.clipping).toEqual([]);
    expect(observations.textOverflow).toEqual([]);
    expect(observations.pageFits).toBe(true);
    expect(observations.alternative).toContain(JSON.stringify(result.document, null, 2));
    for (const glyph of observations.glyphs) { expect(glyph.width).toBeGreaterThan(0); expect(glyph.height).toBeGreaterThan(0); }
    for (let i = 0; i < observations.glyphs.length; i += 1) for (let j = i + 1; j < observations.glyphs.length; j += 1) {
      const a = observations.glyphs[i]; const b = observations.glyphs[j];
      const overlap = a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;
      expect(overlap, `${a.id} and ${b.id} overlap`).toBe(false);
    }
    await info.attach(`${name}-${theme}.svg`, { body: await page.locator('#diagram-viewport').innerHTML(), contentType: 'image/svg+xml' });
    await info.attach(`${name}-${theme}-measurements.json`, { body: JSON.stringify(observations, null, 2), contentType: 'application/json' });
  });
}

for (const theme of ['default', 'dark']) test(`independent pedigree semantics and attachment geometry / ${theme}`, async ({ page }) => {
  await page.evaluate(([source, selectedTheme]) => window.pedigreeQualification.renderSource('semantic-oracle', source, selectedTheme), [semanticSource, theme]);
  const found = await page.evaluate(() => {
    const svg = document.querySelector('#diagram-viewport > svg');
    const people = Object.fromEntries([...svg.querySelectorAll('.pedigree-person')].map(group => {
      const glyph = group.querySelector('.pedigree-glyph'); const b = glyph.getBBox();
      return [group.getAttribute('data-id'), { tag: glyph.localName, fill: glyph.getAttribute('fill'), x: b.x, y: b.y, width: b.width, height: b.height }];
    }));
    const endings = [...svg.querySelectorAll('.pedigree-parentage')].map(group => {
      const path = group.querySelector('path'); const point = path.getPointAtLength(path.getTotalLength());
      return { id: group.getAttribute('data-id'), x: point.x, y: point.y };
    });
    const deceased = svg.querySelector('.pedigree-deceased path:last-child');
    const first = deceased?.getPointAtLength(0);
    const last = deceased?.getPointAtLength(deceased.getTotalLength());
    return {
      people, endings,
      probands: [...svg.querySelectorAll('.pedigree-proband')].map(g => g.getAttribute('data-id')),
      consultands: [...svg.querySelectorAll('.pedigree-consultand')].map(g => g.getAttribute('data-id')),
      probandText: svg.querySelector('.pedigree-proband')?.textContent,
      unionPaths: svg.querySelector('.pedigree-union').querySelectorAll('path').length,
      deceased: deceased ? { x1: first.x, x2: last.x, y1: first.y, y2: last.y } : null,
    };
  });
  expect(Object.fromEntries(Object.entries(found.people).map(([id, p]) => [id, p.tag]))).toEqual({ A: 'rect', B: 'circle', C: 'polygon', D: 'rect' });
  expect(found.people.C.fill).not.toBe(found.people.D.fill);
  expect(found.people.A.y).toBe(found.people.B.y);
  expect(found.people.C.y).toBeGreaterThan(found.people.A.y);
  expect(found.people.C.y).toBe(found.people.D.y);
  expect(found.people.C.x).toBeLessThan(found.people.D.x);
  expect(found.probands).toEqual(['C']); expect(found.consultands).toEqual(['D']); expect(found.probandText).toContain('P');
  expect(found.unionPaths).toBe(2);
  expect(found.deceased).not.toBeNull();
  expect(found.deceased.x1).toBeLessThan(found.deceased.x2); expect(found.deceased.y1).toBeGreaterThan(found.deceased.y2);
  for (const edge of found.endings) {
    const child = found.people[edge.id.endsWith('C') ? 'C' : 'D'];
    expect(Math.abs(edge.x - (child.x + child.width / 2))).toBeLessThan(0.1);
    expect(Math.abs(edge.y - child.y)).toBeLessThan(0.1);
  }
});

for (const theme of ['default', 'dark']) test(`maximum-length identifier retains measured readable labels / ${theme}`, async ({ page }) => {
  const id = `P${'L'.repeat(63)}`;
  const source = `pedigree-beta\ndata synthetic\nsource S "Original synthetic record"\nperson ${id} "[Person A]" symbol=square source=S\nperson CHILD "[Person B — Māori, 中文, café, Ω]" symbol=diamond source=S\nparent R ${id} -> CHILD certainty=reported source=S`;
  await page.evaluate(([value, selectedTheme]) => window.pedigreeQualification.renderSource('maximum-identity', value, selectedTheme), [source, theme]);
  const observed = await page.evaluate(() => [...document.querySelectorAll('.pedigree-person')].map(group => {
    const glyph = group.querySelector('.pedigree-glyph').getBBox();
    const centre = glyph.x + glyph.width / 2;
    return { id: group.getAttribute('data-id'),
      labels: [...group.querySelectorAll('text')].map(text => {
        const box = text.getBBox();
        return { value: text.textContent, left: box.x - centre, right: box.x + box.width - centre, height: box.height };
      }),
    };
  }));
  expect(observed.map(person => person.id).sort()).toEqual(['CHILD', id].sort());
  const identityLines = [];
  let visibleId = '';
  for (const label of observed.find(person => person.id === id).labels) {
    if (visibleId.length >= id.length) break;
    identityLines.push(label.value);
    visibleId += label.value;
  }
  // A long identity is deliberately wrapped. Every character must remain visible
  // in source order, and each actual rendered line must still fit its column.
  expect(identityLines.length).toBeGreaterThan(1);
  expect(visibleId).toBe(id);
  for (const person of observed) for (const label of person.labels) {
    expect(label.left).toBeGreaterThanOrEqual(-101); expect(label.right).toBeLessThanOrEqual(101); expect(label.height).toBeGreaterThan(0);
  }
});

test('keyboard navigation preserves readable scale and reveals the complete reading record', async ({ page }) => {
  await page.evaluate(() => window.pedigreeQualification.renderFixture('long-labels.mmd'));
  const viewport = page.locator('#diagram-viewport');
  await viewport.focus(); await expect(viewport).toBeFocused();
  const before = await viewport.evaluate(node => node.scrollTop);
  await page.keyboard.press('PageDown');
  await expect.poll(() => viewport.evaluate(node => node.scrollTop)).toBeGreaterThan(before);
  const summary = page.locator('#reading-details summary');
  await summary.focus(); await page.keyboard.press('Enter');
  await expect(page.locator('#reading-details')).toHaveAttribute('open', '');
  await expect(page.locator('#reading-alternative')).toBeVisible();
});

test('failed source clears stale output and a subsequent valid render recovers', async ({ page }) => {
  const failed = await page.evaluate(async () => {
    try { await window.pedigreeQualification.renderSource('invalid', 'pedigree-beta\ndata synthetic\nunsupported'); return false; }
    catch { return true; }
  });
  expect(failed).toBe(true);
  await expect(page.locator('#diagram-viewport > svg')).toHaveCount(0);
  expect(await page.evaluate(() => window.pedigreeQualification.current)).toBeNull();
  await page.evaluate(name => window.pedigreeQualification.renderFixture(name, 'dark'), names[0]);
  await expect(page.locator('#diagram-viewport > svg')).toHaveCount(1);
});
