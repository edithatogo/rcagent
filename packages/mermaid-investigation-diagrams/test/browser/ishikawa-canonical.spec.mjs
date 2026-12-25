import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';

const directory = new URL('../../examples/canonical/', import.meta.url);
const names = ['ishikawa.json','ishikawa_flowchart.json','ishikawa_flowchart_complex.json'];
// Missing Python-produced fixtures fail collection; this lane has no optional cases.
const views = await Promise.all(names.map(async name => JSON.parse(await readFile(new URL(name,directory),'utf8'))));
const [native, fallback, complex] = views;
const sha = value => createHash('sha256').update(value).digest('hex');
const normalise = text => text.replace(/\s+/gu,' ').trim();

test.beforeEach(async ({page,baseURL},testInfo) => {
  await page.route('**/*',async route => {
    if (new URL(route.request().url()).origin !== new URL(baseURL).origin) throw new Error('Unexpected external request');
    await route.continue();
  });
  await page.goto('/');
  await page.evaluate(() => window.mermaidQualification.ready);
  await page.evaluate(() => window.canonicalQualification.ready);
  if (testInfo.project.name === 'chromium-css-zoom-200') await page.evaluate(() => { document.documentElement.style.zoom = '2'; });
});

async function completeLabels(svg,bindings) {
  const visible = await svg.locator('text').evaluateAll(elements => elements.map(element => {
    const spans = [...element.querySelectorAll('tspan')];
    return (spans.length ? spans.map(span => span.textContent).join(' ') : element.textContent).replace(/\s+/gu,' ').trim();
  }));
  const counts = new Map();
  for (const binding of bindings) {
    const label = normalise(binding.display_label);
    expect(label).not.toBe('');
    counts.set(label,(counts.get(label) ?? 0) + 1);
  }
  for (const [label,count] of counts) expect(visible.filter(text => text === label),'Complete visible binding: '+label).toHaveLength(count);
}

async function nativeContrast(svg) {
  return svg.evaluate(element => {
    const luminance = colour => {
      const match = colour.match(/^rgba?\((\d+)[, ]+(\d+)[, ]+(\d+)/u);
      if (!match) throw new Error('Expected computed RGB colour');
      return match.slice(1).map(Number).map(c => c/255).map(c => c <= .04045 ? c/12.92 : ((c+.055)/1.055)**2.4)
        .reduce((sum,c,index) => sum+c*[.2126,.7152,.0722][index],0);
    };
    const ratio = (foreground,background) => (Math.max(foreground,background)+.05)/(Math.min(foreground,background)+.05);
    const background = element.querySelector('[data-background]');
    if (!background) throw new Error('Missing standalone background');
    const backgroundL = luminance(getComputedStyle(background).fill);
    const graphics = [...element.querySelectorAll('.ishikawa-spine,.ishikawa-branch,.ishikawa-sub-branch,.ishikawa-head,.ishikawa-label-box,.ishikawa-arrow')]
      .map(node => {
        const style = getComputedStyle(node);
        const foreground = luminance(node.classList.contains('ishikawa-arrow') ? style.fill : style.stroke);
        return ratio(foreground,backgroundL);
      });
    const boxedText = [];
    for (const [kind,groupSelector,textSelector,fillSelector] of [
      ['head','.ishikawa-head-group','.ishikawa-head-label','path.ishikawa-head'],
      ['category','.ishikawa-label-group','text','rect.ishikawa-label-box'],
    ]) {
      const groups = [...element.querySelectorAll(groupSelector)];
      if (!groups.length) throw new Error('Missing native '+kind+' label group');
      for (const group of groups) {
        const box = group.querySelector(fillSelector);
        const texts = [...group.querySelectorAll(textSelector)];
        if (!box || !texts.length) throw new Error('Missing native '+kind+' text or local fill');
        const localBackgroundL = luminance(getComputedStyle(box).fill);
        for (const text of texts) boxedText.push({kind,contrast:ratio(luminance(getComputedStyle(text).fill),localBackgroundL)});
      }
    }
    return {graphics,boxedText};
  });
}

// The common canonical suite discovers all three files and applies actual hosted
// geometry, text contrast, full-size scrolling and exported-SVG re-import checks.
// This method lane adds exact placement labels, route identity and native local-fill contrast.
for (const theme of ['default','dark']) test('Ishikawa native candidate and explicit fallback preserve complete '+theme+' source readings',async ({page,browser},testInfo) => {
  for (const key of ['method','profile','record_fingerprint','input_fingerprint','reading_json']) expect(native[key]).toBe(fallback[key]);
  expect(native.reading).toEqual(fallback.reading);
  expect(native.method).toBe('ishikawa');
  expect(native.profile).toBe('ishikawa-exploratory-1');
  expect(native.view_fingerprint).not.toBe(fallback.view_fingerprint);
  expect(native.limitations.join(' ')).toContain('bounded candidate');
  expect(fallback.limitations.join(' ')).toContain('flowchart fallback');
  expect(complex.limitations.join(' ')).toContain('flowchart fallback');
  expect(complex.reading.bindings.some(row => row.depth > 2)).toBe(true);
  expect(complex.reading.bindings.some(row => row.kind === 'unclassified_factor')).toBe(true);
  const placements = complex.reading.bindings.filter(row => row.kind === 'placement');
  expect(new Set(placements.map(row => row.canonical_id)).size).toBeLessThan(placements.length);
  const errors = [];
  page.on('pageerror',error => errors.push(error.message));
  for (const [index,name] of names.entries()) {
    const view = views[index];
    const actual = await page.evaluate(async ({name,theme}) => window.canonicalQualification.renderFixture(name,theme),{name,theme});
    expect(actual).toEqual(view);
    const svg = page.locator('#diagram-viewport > svg');
    await expect(svg).toHaveAccessibleName(/\S/u);
    await expect(svg).toHaveAttribute('role','graphics-document document');
    await expect(svg.locator('script,foreignObject,iframe,image,a')).toHaveCount(0);
    await completeLabels(svg,view.reading.bindings);
    expect(JSON.parse(await svg.locator('desc[data-canonical-view]').textContent())).toEqual(view);
    const descriptionId = await svg.getAttribute('aria-describedby');
    await expect(svg.locator('desc[id="'+descriptionId+'"]')).toContainText(view.reading_json);
    await expect(page.locator('#source-declarations')).toHaveText(view.mermaid);
    await expect(page.locator('#reading-alternative')).toContainText(JSON.stringify(JSON.parse(view.reading_json), null, 2));
    for (const limitation of view.limitations) await expect(page.locator('#reading-alternative')).toContainText(limitation);
    if (name === 'ishikawa.json') {
      await expect(svg.locator('.ishikawa')).toHaveCount(1);
      const contrast = await nativeContrast(svg);
      expect(contrast.graphics.length).toBeGreaterThan(0);
      expect(Math.min(...contrast.graphics)).toBeGreaterThanOrEqual(3);
      for (const item of contrast.boxedText) expect(item.contrast,item.kind+' text against its local fill').toBeGreaterThanOrEqual(4.5);
      const headText = svg.locator('.ishikawa-head-group .ishikawa-head-label');
      const originalStyle = await headText.evaluate(text => {
        const box = text.closest('.ishikawa-head-group').querySelector('path.ishikawa-head');
        if (!box) throw new Error('Missing native head fill for contrast control');
        const original = text.getAttribute('style');
        text.style.setProperty('fill',getComputedStyle(box).fill,'important');
        return original;
      });
      try {
        const control = await nativeContrast(svg);
        expect(control.boxedText.find(item => item.kind === 'head').contrast).toBeLessThan(4.5);
      } finally {
        await headText.evaluate((text,style) => {
          if (style === null) text.removeAttribute('style');
          else text.setAttribute('style',style);
        },originalStyle);
      }
      expect(await nativeContrast(svg)).toEqual(contrast);
      for (let step=0;step<4;step++) await page.keyboard.press('Tab');
      await expect(page.locator('#diagram-viewport')).toBeFocused();
      await expect(page.locator('#diagram-viewport')).toHaveAccessibleName(/ishikawa.*diagram viewport/u);
      await page.keyboard.press('Tab');
      await expect(page.locator('#reading-details summary')).toBeFocused();
      await page.keyboard.press('Enter');
      await expect(page.locator('#reading-alternative')).toBeVisible();
    } else {
      await expect(svg.locator('.ishikawa')).toHaveCount(0);
    }
    const serialized = await svg.evaluate(node => new XMLSerializer().serializeToString(node));
    await testInfo.attach(name+'-source-reading-receipt',{body:JSON.stringify({
      fixture:name,theme,browser:browser.browserType().name(),browserVersion:browser.version(),
      viewport:page.viewportSize(),presentation:testInfo.project.metadata,
      view_fingerprint:view.view_fingerprint,source_sha256:sha(view.mermaid),svg_sha256:sha(serialized),
      complete_bindings:view.reading.bindings.length,
    },null,2),contentType:'application/json'});
  }
  expect(errors).toEqual([]);
});
