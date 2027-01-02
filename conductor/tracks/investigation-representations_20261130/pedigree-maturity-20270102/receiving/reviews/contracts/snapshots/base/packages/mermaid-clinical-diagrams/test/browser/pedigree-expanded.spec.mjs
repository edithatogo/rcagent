import { test, expect } from '@playwright/test';

test.beforeEach(async ({ page }, info) => {
  await page.goto('/');
  await page.evaluate(() => window.pedigreeQualification.ready);
  if (info.project.metadata.presentationScale === 2) await page.evaluate(() => { document.body.style.zoom = '2'; });
});

async function show(page, name, theme) {
  const result = await page.evaluate(([fixture, selectedTheme]) => window.pedigreeQualification.renderFixture(fixture, selectedTheme), [name, theme]);
  expect(result.diagramType).toBe('rcagent-pedigree');
  expect(result.warnings).toEqual([]);
  return result;
}

for (const theme of ['default', 'dark']) {
  test('multiple-birth subgroup bars preserve excluded siblings and supplied order / ' + theme, async ({ page }, info) => {
    await show(page, 'multiple-births.mmd', theme);
    const result = await page.evaluate(() => {
      const groups = [...document.querySelectorAll('.pedigree-multiple-birth')];
      const geometry = groups.map(group => ({
        id: group.getAttribute('data-id'),
        origins: [...group.querySelectorAll('.pedigree-multiple-birth-branch')].map(path => {
          const point = path.getPointAtLength(0); return { x: point.x, y: point.y };
        }),
        bars: group.querySelectorAll('.pedigree-monozygotic-connector').length,
        question: group.querySelector('.pedigree-zygosity-unknown')?.textContent ?? null,
      }));
      const mixed = groups.find(group => group.getAttribute('data-id') === 'MIXED');
      const excluded = [...mixed.querySelectorAll('.pedigree-multiple-birth-branch')].find(path => path.getAttribute('data-id') === 'T2');
      const start = excluded.getPointAtLength(0); const end = excluded.getPointAtLength(excluded.getTotalLength());
      const cross = (a, b, c) => (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
      const crossings = [...mixed.querySelectorAll('.pedigree-monozygotic-connector')].filter(path => {
        const a = path.getPointAtLength(0); const b = path.getPointAtLength(path.getTotalLength());
        return cross(a, b, start) * cross(a, b, end) < -0.01 && cross(start, end, a) * cross(start, end, b) < -0.01;
      }).length;
      const centres = Object.fromEntries([...document.querySelectorAll('.pedigree-person')].map(person => {
        const box = person.querySelector('.pedigree-glyph').getBBox();
        return [person.getAttribute('data-id'), box.x + box.width / 2];
      }));
      return { geometry, crossings, centres };
    });
    expect(result.geometry.map(group => group.id)).toEqual(['MONO', 'DI', 'UNKNOWN', 'MIXED']);
    for (const group of result.geometry) {
      for (const point of group.origins) expect(point).toEqual(group.origins[0]);
      if (['DI', 'UNKNOWN'].includes(group.id)) expect(group.bars).toBe(0);
      else expect(group.bars).toBeGreaterThan(0);
      expect(group.question).toBe(group.id === 'UNKNOWN' ? '?' : null);
    }
    expect(result.crossings).toBe(0);
    expect(result.centres.T1).toBeLessThan(result.centres.T2);
    expect(result.centres.T2).toBeLessThan(result.centres.T3);
    await info.attach('multiple-birth-semantics.json', { body: JSON.stringify(result, null, 2), contentType: 'application/json' });
  });

  test('adoptive placement and typed descent use actual measured SVG geometry / ' + theme, async ({ page }) => {
    await show(page, 'adoption-and-fostering.mmd', theme);
    const result = await page.evaluate(() => {
      const people = Object.fromEntries([...document.querySelectorAll('.pedigree-person')].map(person => {
        const box = person.querySelector('.pedigree-glyph').getBBox();
        return [person.getAttribute('data-id'), { x: box.x + box.width / 2, brackets: person.querySelectorAll('.pedigree-adoption-bracket').length }];
      }));
      const lines = Object.fromEntries([...document.querySelectorAll('.pedigree-parentage')].map(group => [
        group.getAttribute('data-id'), group.querySelector('.pedigree-parentage-line').getAttribute('stroke-dasharray'),
      ]));
      return { people, lines };
    });
    expect(result.people.CHILD.brackets).toBe(2);
    expect(result.people.FOSTERED.brackets).toBe(0);
    expect(Math.abs(result.people.CHILD.x - (result.people.A1.x + result.people.A2.x) / 2)).toBeLessThan(0.1);
    expect(result.lines.G1C).toBeNull();
    expect(result.lines.A1C).toBe('6 4');
    expect(result.lines.F1C).toBe('2 4');
    expect(result.lines.S1C).toBe('8 3 2 3');
  });

  test('ART annotations retain donor, gestational and intended roles independently / ' + theme, async ({ page }) => {
    const rendered = await show(page, 'assisted-reproduction.mmd', theme);
    const result = await page.evaluate(() => ({
      roles: Object.fromEntries([...document.querySelectorAll('.pedigree-person')].map(person => [person.getAttribute('data-id'), person.querySelector('.pedigree-reproductive-role')?.textContent ?? null])),
      unions: document.querySelectorAll('.pedigree-union').length,
      reading: document.querySelector('.pedigree-reading-alternative').textContent,
      complete: document.getElementById('reading-alternative').textContent,
    }));
    expect(result.roles).toEqual({ SPERM: 'D', OOCYTE: null, CARRIER: 'G', INTENDED: null, CHILD: null });
    expect(result.unions).toBe(0);
    expect(result.reading).toContain('EVENT_ONLY');
    expect(result.reading).toContain('none supplied');
    expect(result.complete).toContain(JSON.stringify(rendered.document, null, 2));
  });

  test('pregnancy markers remain readable over solid finding fill / ' + theme, async ({ page }) => {
    await show(page, 'pregnancy-outcomes.mmd', theme);
    const result = await page.evaluate(() => {
      const people = Object.fromEntries([...document.querySelectorAll('.pedigree-person')].map(person => [person.getAttribute('data-id'), person]));
      const pregnancy = people.OUTCOME0.querySelector('.pedigree-pregnancy-marker');
      const halo = pregnancy.previousElementSibling;
      const glyph = people.OUTCOME0.querySelector('.pedigree-glyph');
      const markerBox = pregnancy.getBBox(); const glyphBox = glyph.getBBox();
      return {
        marker: pregnancy.textContent, markerFill: getComputedStyle(pregnancy).fill,
        haloStroke: getComputedStyle(halo).stroke, haloWidth: Number(halo.getAttribute('stroke-width')),
        markerBox: { x: markerBox.x, y: markerBox.y, width: markerBox.width, height: markerBox.height },
        glyphBox: { x: glyphBox.x, y: glyphBox.y, width: glyphBox.width, height: glyphBox.height },
        deceased: Object.fromEntries(Object.entries(people).map(([id, person]) => [id, person.querySelectorAll('.pedigree-deceased').length])),
        lossSlashes: Object.fromEntries(Object.entries(people).map(([id, person]) => [id, person.querySelectorAll('.pedigree-pregnancy-loss-slash').length])),
        annotation: people.OUTCOME5.querySelector('.pedigree-pregnancy-outcome').textContent,
        date: document.querySelector('.pedigree-reading-alternative').textContent.includes('pregnancy outcome date: approximate 2000-04'),
      };
    });
    expect(result.marker).toBe('P');
    expect(result.markerFill).not.toBe(result.haloStroke);
    expect(result.haloWidth).toBeGreaterThan(0);
    expect(result.markerBox.width).toBeGreaterThan(0);
    expect(result.markerBox.height).toBeGreaterThan(0);
    expect(result.markerBox.x).toBeGreaterThanOrEqual(result.glyphBox.x);
    expect(result.markerBox.x + result.markerBox.width).toBeLessThanOrEqual(result.glyphBox.x + result.glyphBox.width);
    expect(result.deceased.OUTCOME2).toBe(1);
    expect(result.deceased.OUTCOME5).toBe(0);
    expect(result.lossSlashes.OUTCOME3).toBe(0);
    expect(result.lossSlashes.OUTCOME4).toBe(1);
    expect(result.lossSlashes.OUTCOME5).toBe(1);
    expect(result.annotation).toBe('ECT');
    expect(result.date).toBe(true);
  });

  test('condition partitions localise carrier and presymptomatic meaning / ' + theme, async ({ page }) => {
    await show(page, 'multiple-conditions.mmd', theme);
    const result = await page.evaluate(() => [...document.querySelectorAll('.pedigree-person')].map(person => ({
      id: person.getAttribute('data-id'),
      sectors: [...person.querySelectorAll('.pedigree-condition')].map(condition => ({
        id: condition.getAttribute('data-id'),
        carrierMarks: condition.querySelectorAll('.pedigree-carrier-hatch').length,
        presymptomatic: condition.querySelectorAll('.pedigree-presymptomatic').length,
        fill: condition.querySelector('.pedigree-condition-sector').getAttribute('fill'),
        missing: condition.querySelector('.pedigree-condition-marker')?.textContent ?? null,
      })),
    })));
    for (const person of result) {
      expect(person.sectors.map(condition => condition.id)).toEqual(['C1', 'C2', 'C3', 'C4']);
      expect(person.sectors[0].carrierMarks).toBeGreaterThan(0);
      expect(person.sectors[0].presymptomatic).toBe(0);
      expect(person.sectors[1].carrierMarks).toBe(0);
      expect(person.sectors[1].presymptomatic).toBe(1);
      expect(person.sectors[3].missing).toBe('-');
      expect(person.sectors[0].fill).not.toBe(person.sectors[3].fill);
    }
  });

  test('relationship history distinguishes recorded infertility, evaluation and counts / ' + theme, async ({ page }) => {
    await show(page, 'relationship-history.mmd', theme);
    const result = await page.evaluate(() => ({
      bars: [...document.querySelectorAll('.pedigree-reproductive-status')].map(group => [group.getAttribute('data-id'), group.querySelectorAll('.pedigree-reproductive-bar').length]),
      evaluations: [...document.querySelectorAll('.pedigree-person')].filter(person => person.querySelector('.pedigree-evaluated')).map(person => person.getAttribute('data-id')),
      counts: [...document.querySelectorAll('.pedigree-aggregate-count')].map(node => node.textContent),
      breaks: document.querySelectorAll('.pedigree-relationship-break').length,
      parentages: document.querySelectorAll('.pedigree-parentage').length,
    }));
    expect(Object.fromEntries(result.bars)).toEqual({ U: 2, A: 1 });
    expect(result.evaluations).toEqual(['A']);
    expect(result.counts).toEqual(['4', 'n']);
    expect(result.breaks).toBe(1);
    expect(result.parentages).toBe(1);
  });

  test('mutually exclusive parentage hypotheses have visible candidate labels / ' + theme, async ({ page }) => {
    await show(page, 'alternative-parentage.mmd', theme);
    const result = await page.evaluate(() => ({
      labels: [...document.querySelectorAll('.pedigree-parentage')].map(edge => ({
        id: edge.getAttribute('data-id'), text: [...edge.querySelectorAll('text')].map(node => node.textContent).join(' '),
      })),
      legend: document.querySelector('.pedigree-header').textContent,
    }));
    expect(result.labels.map(label => label.id)).toEqual(['AB', 'BA']);
    expect(result.labels[0].text).toBe('?1');
    expect(result.labels[1].text).toBe('?2');
    expect(result.legend).toContain('Candidate ?1 = H1');
    expect(result.legend).toContain('Candidate ?2 = H2');
  });
}

test('the example browser host refuses a clinical declaration and clears stale output', async ({ page }) => {
  const denied = await page.evaluate(async () => {
    const synthetic = window.pedigreeQualification.fixtures.find(item => item.name === 'basic.mmd').source;
    try {
      await window.pedigreeQualification.renderSource('synthetic-admission-code-path', synthetic.replace('data synthetic', 'data clinical'));
      return false;
    } catch { return true; }
  });
  expect(denied).toBe(true);
  await expect(page.locator('#diagram-viewport > svg')).toHaveCount(0);
  expect(await page.evaluate(() => window.pedigreeQualification.current)).toBeNull();
});
