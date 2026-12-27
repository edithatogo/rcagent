import { attachRender } from '../helpers/attach-render.mjs';
import { test, expect } from '@playwright/test';
import { readFile, readdir } from 'node:fs/promises';
import { createHash } from 'node:crypto';

const exampleDirectory = new URL('../../examples/', import.meta.url);
const fixtureNames = (await readdir(exampleDirectory)).filter(name => /^[a-z][a-z0-9-]*\.mmd$/u.test(name)).sort();
const requiredKinds = ['accimap', 'bowtie', 'bpmn', 'causalloop', 'domainstorytelling', 'eventtree', 'faulttree', 'fram', 'seips', 'stamp', 'swisscheese', 'xmrchart'];
const sha256 = value => createHash('sha256').update(value).digest('hex');

test.beforeEach(async ({ page, baseURL }, testInfo) => {
  await page.route('**/*', async route => {
    if (new URL(route.request().url()).origin !== new URL(baseURL).origin) {
      throw new Error(`Unexpected external request: ${route.request().url()}`);
    }
    await route.continue();
  });
  await page.goto('/');
  await page.evaluate(() => window.mermaidQualification.ready);
  if (testInfo.project.name === 'chromium-css-zoom-200') {
    // This checks a declared 200% CSS presentation. It is not a claim about native browser zoom.
    await page.evaluate(() => { document.documentElement.style.zoom = '2'; });
  }
});

test('every required diagram is registered through the public index and has an executable example', async ({ page }) => {
  const registrations = await page.evaluate(() => window.mermaidQualification.registrations);
  expect(registrations.sort()).toEqual(requiredKinds.map(kind => `rcagent-${kind}`).sort());
  for (const kind of requiredKinds) expect(fixtureNames).toContain(`${kind}.mmd`);
});

/** Bounds below come from the browser's live SVG geometry, never a stub or renderer estimate. */
async function measure(page) {
  return page.locator('#diagram-viewport > svg').evaluate(svg => {
    const viewBox = svg.viewBox.baseVal;
    const matrix = svg.getScreenCTM();
    if (!matrix) throw new Error('SVG has no rendered screen transformation');
    const inverse = matrix.inverse();
    const bounds = element => {
      const box = element.getBBox();
      const screen = element.getScreenCTM();
      if (!screen) throw new Error('SVG element has no rendered transformation');
      const transform = inverse.multiply(screen);
      const points = [[box.x,box.y],[box.x+box.width,box.y],[box.x,box.y+box.height],[box.x+box.width,box.y+box.height]]
        .map(([x,y]) => new DOMPoint(x,y).matrixTransform(transform));
      return { x: Math.min(...points.map(point => point.x)), y: Math.min(...points.map(point => point.y)),
        right: Math.max(...points.map(point => point.x)), bottom: Math.max(...points.map(point => point.y)) };
    };
    const overlap = (a,b) => Math.min(a.right,b.right) - Math.max(a.x,b.x) > 2 && Math.min(a.bottom,b.bottom) - Math.max(a.y,b.y) > 2;
    const texts = [...svg.querySelectorAll('text')].filter(text => text.textContent.trim()).map(text => ({
      text: text.textContent, box: bounds(text), fontSize: Number.parseFloat(getComputedStyle(text).fontSize),
      fill: getComputedStyle(text).fill,
      node: text.closest('[data-node-id]')?.getAttribute('data-node-id') ?? null,
      edge: text.closest('[data-edge-id]')?.getAttribute('data-edge-id') ?? null,
    }));
    const outside = texts.filter(({box}) => !Object.values(box).every(Number.isFinite) || box.x < viewBox.x - 2 || box.y < viewBox.y - 2 || box.right > viewBox.x + viewBox.width + 2 || box.bottom > viewBox.y + viewBox.height + 2);
    const collisions = [];
    for (let a=0; a<texts.length; a++) for (let b=a+1; b<texts.length; b++) {
      if (overlap(texts[a].box,texts[b].box)) collisions.push({ first:texts[a].text, second:texts[b].text, firstBox:texts[a].box, secondBox:texts[b].box });
    }
    const nodes = [...svg.querySelectorAll('[data-node-id]')].filter(node => !['pool','lane'].includes(node.getAttribute('data-node-type')))
      .map(node => ({ id:node.getAttribute('data-node-id'), box:bounds(node) }));
    const edgeOverNodes = texts.filter(text => text.edge).flatMap(text => nodes.filter(node => overlap(text.box,node.box)).map(node => ({edge:text.edge,node:node.id,text:text.text})));
    const rgb = colour => {
      const match = colour.match(/^rgba?\((\d+)[, ]+(\d+)[, ]+(\d+)/u);
      if (!match) throw new Error(`Unexpected computed colour ${colour}`);
      return match.slice(1).map(Number);
    };
    const luminance = colour => rgb(colour).map(channel => channel/255).map(channel => channel <= .04045 ? channel/12.92 : ((channel+.055)/1.055)**2.4)
      .reduce((sum,channel,index) => sum + channel*[.2126,.7152,.0722][index],0);
    // These renderers put each node's outer shape before its internal symbols.
    // Sample that carrier, not decorative ink such as a filled BPMN envelope.
    // FTA gates and Swiss plates use paths; unfilled BPMN pool/lane frames expose
    // the overall background. Both an outer surface and the overall background
    // are checked because some node captions sit outside their outer symbol.
    const carriers = new Map();
    const sample = (element,purpose) => {
      if (!element) throw new Error(`Missing contrast background carrier: ${purpose}`);
      if (!carriers.has(element)) carriers.set(element,purpose);
    };
    for (const element of svg.querySelectorAll('[data-background]')) sample(element,'diagram-background');
    for (const node of svg.querySelectorAll('[data-node-id]')) {
      const outer = [...node.children].find(child => child.matches('rect,ellipse,polygon,circle,path'));
      sample(outer,'node-outer');
    }
    // labelBox() emits a backing rect immediately before every edge/loop label.
    for (const label of svg.querySelectorAll('text.edge-label')) {
      const backing = label.previousElementSibling;
      if (backing?.localName !== 'rect') throw new Error('Relationship label has no background carrier');
      sample(backing,'relationship-label');
    }
    for (const [selector,purpose] of [
      ['[data-baseline-window]','xmr-baseline'],
      ['[data-aspect] > circle','fram-aspect-label'],
      ['[data-step] > circle','story-step-label'],
      ['[data-layer="level-bands"] [data-level] > rect','accimap-level'],
      ['[data-region="work-system"] > rect','seips-work-system'],
    ]) for (const element of svg.querySelectorAll(selector)) sample(element,purpose);
    const backgroundSamples = [...carriers].map(([element,purpose]) => {
      const style = getComputedStyle(element);
      return {
        purpose, shape:element.localName, fill:style.fill,
        fillOpacity:Number.parseFloat(style.fillOpacity), opacity:Number.parseFloat(style.opacity),
        node:element.closest('[data-node-id]')?.getAttribute('data-node-id') ?? null,
        edge:element.closest('[data-edge-id]')?.getAttribute('data-edge-id') ?? null,
        panel:element.closest('[data-panel]')?.getAttribute('data-panel') ?? null,
      };
    }).filter(sample => sample.fill !== 'none' && sample.fill !== 'transparent');
    if (!backgroundSamples.length) throw new Error('No diagram backgrounds were sampled for contrast');
    // Keep the conservative cross-product of all text colours and actual carrier
    // fills, including both endpoints of translucent surface/background blends.
    const colours = [...new Set(backgroundSamples.map(sample => sample.fill))];
    const contrast = texts.map(text => {
      const samples = colours.map(background => {
        const a=luminance(text.fill),b=luminance(background);
        return {background,ratio:(Math.max(a,b)+.05)/(Math.min(a,b)+.05)};
      });
      const worst = samples.reduce((left,right) => left.ratio <= right.ratio ? left : right);
      return {text:text.text,foreground:text.fill,...worst};
    });
    return {
      width:viewBox.width,height:viewBox.height,displayWidth:svg.getBoundingClientRect().width,
      textCount:texts.length,minimumFontSize:Math.min(...texts.map(text => text.fontSize)),
      outside,collisions,edgeOverNodes,backgroundSamples,lowContrast:contrast.filter(item => item.ratio < 4.5),
      actualBrowserGeometry:true,geometryMocks:false,
    };
  });
}

for (const fixture of fixtureNames) for (const theme of ['default','dark']) {
  test(`${fixture} renders readable ${theme} SVG with complete metadata`, async ({ page, browser }, testInfo) => {
    const errors=[]; page.on('pageerror',error=>errors.push(error.message));
    const rendered = await page.evaluate(async ({fixture,theme}) => window.mermaidQualification.renderFixture(fixture,theme), {fixture,theme});
    expect(rendered.diagramType).toBe(`rcagent-${fixture.replace(/\.mmd$/u,'')}`);
    const svg = page.locator('#diagram-viewport > svg');
    // Mermaid 12.4's public render step applies its graphics-document role and
    // document fallback after the external renderer finishes (src/accessibility.ts).
    await expect(svg).toHaveAttribute('role','graphics-document document');
    await expect(svg).toHaveAttribute('aria-roledescription',rendered.diagramType);
    await expect(svg).toHaveAccessibleName(/\S/u);
    await expect(svg.locator('script,foreignObject,iframe,image,a')).toHaveCount(0);
    const report = await measure(page);
    const source = await readFile(new URL(fixture,exampleDirectory),'utf8');
    const serialized = await svg.evaluate(node => new XMLSerializer().serializeToString(node));
    await testInfo.attach('geometry-and-environment', {body:JSON.stringify({...report,fixture,theme,browser:browser.browserType().name(),browserVersion:browser.version(),viewport:page.viewportSize(),presentation:testInfo.project.metadata,source_sha256:sha256(source),svg_sha256:sha256(serialized)},null,2),contentType:'application/json'});
    await attachRender(testInfo, 'rendered-svg', serialized, 'image/svg+xml');
    await attachRender(testInfo, 'viewport', await page.screenshot(), 'image/png');
    expect(report.textCount).toBeGreaterThan(0);
    expect(report.width).toBeGreaterThan(0); expect(report.height).toBeGreaterThan(0);
    expect(report.minimumFontSize).toBeGreaterThanOrEqual(14);
    expect(report.displayWidth).toBeGreaterThanOrEqual(report.width - 1);
    if (testInfo.project.name === 'chromium-css-zoom-200') expect(report.displayWidth).toBeGreaterThanOrEqual(report.width * 2 - 1);
    expect(report.outside,'Actual text must remain within the SVG canvas').toEqual([]);
    expect(report.collisions,'Actual text labels must not obscure each other').toEqual([]);
    expect(report.edgeOverNodes,'Relationship labels must not cover nodes').toEqual([]);
    expect(report.backgroundSamples.length,'Contrast checks must sample actual diagram backgrounds').toBeGreaterThan(0);
    expect(report.lowContrast,'14px text must achieve 4.5:1 contrast against diagram surfaces').toEqual([]);
    expect(errors).toEqual([]);
    const reading = page.locator('#reading-alternative');
    const alternative = await reading.textContent();
    expect(alternative).toContain(JSON.stringify(rendered.model,null,2));
    expect(alternative).toContain(JSON.stringify(rendered.analysis,null,2));
    await expect(page.locator('#source-declarations')).toHaveText(source);
    const size = await page.evaluate(() => ({actual:document.documentElement.scrollWidth,available:document.documentElement.clientWidth}));
    expect(size.actual,'Only the focusable diagram viewport may overflow the narrow page').toBeLessThanOrEqual(size.available+1);
  });
}

test('keyboard focus, intrinsic overflow and the reading alternative remain usable', async ({ page }) => {
  await page.evaluate(() => window.mermaidQualification.renderFixture('bowtie.mmd','default'));
  await page.keyboard.press('Tab');
  await expect(page.locator('#diagram-select')).toBeFocused();
  await page.keyboard.press('Tab'); await expect(page.locator('#theme-select')).toBeFocused();
  await page.keyboard.press('Tab'); await expect(page.getByRole('button',{name:'Render diagram'})).toBeFocused();
  await page.keyboard.press('Tab');
  const viewport = page.locator('#diagram-viewport');
  await expect(viewport).toBeFocused();
  await expect(viewport).toHaveAccessibleName(/diagram viewport/u);
  await expect(viewport).toHaveCSS('outline-style','solid');
  expect(await viewport.evaluate(node => Number.parseFloat(getComputedStyle(node).outlineWidth))).toBeGreaterThanOrEqual(3);
  const dimensions = await viewport.evaluate(node => ({width:node.clientWidth,content:node.scrollWidth,height:node.clientHeight,contentHeight:node.scrollHeight}));
  expect(dimensions.content).toBeGreaterThan(dimensions.width);
  await page.keyboard.press('ArrowRight');
  await expect.poll(() => viewport.evaluate(node => node.scrollLeft)).toBeGreaterThan(0);
  expect(dimensions.contentHeight).toBeGreaterThan(dimensions.height);
  await page.keyboard.press('PageDown');
  await expect.poll(() => viewport.evaluate(node => node.scrollTop)).toBeGreaterThan(0);
  await page.keyboard.press('Tab');
  const summary = page.locator('#reading-details summary');
  await expect(summary).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.locator('#reading-alternative')).toBeVisible();
  const current = await page.evaluate(() => window.mermaidQualification.current);
  await expect(page.locator('#reading-alternative')).toContainText(current.model.title);
});

test('long literal markup is readable text and never executable SVG', async ({ page }) => {
  const literal = '<script>window.unexpectedExecution=1</script> ' + 'UnbrokenLabel'.repeat(28) + ' 漢字 é';
  const source = `bowtie-beta\ntitle "Literal text qualification"\nhazard H "Synthetic hazard"\ntopEvent TOP "Synthetic loss of control"\nthreat T ${JSON.stringify(literal)}\nconsequence C "Synthetic consequence"\nthreatPath T --> TOP\nconsequencePath TOP --> C\n`;
  await page.evaluate(({source}) => window.mermaidQualification.renderSource('literal-label',source,'dark'), {source});
  const svg = page.locator('#diagram-viewport > svg');
  await expect(svg.locator('script,a,foreignObject,image')).toHaveCount(0);
  expect(await page.evaluate(() => window.unexpectedExecution)).toBeUndefined();
  expect(await svg.textContent()).toContain('<script>');
  const report = await measure(page);
  expect(report.outside).toEqual([]);
  expect(report.collisions).toEqual([]);
  expect(report.edgeOverNodes).toEqual([]);
  expect(await page.locator('#reading-alternative').textContent()).toContain(literal);
});

test('standalone browser host rejects source resource configuration before mounting', async ({ page }) => {
  const externalRequests=[];
  page.on('request',request=>{if(request.url().includes('example.invalid'))externalRequests.push(request.url());});
  const before=await page.locator('#diagram-viewport').innerHTML();
  const errors=await page.evaluate(async()=>{
    const source=window.mermaidQualification.fixtures.find(fixture=>fixture.name==='bowtie.mmd').source;
    const prefixes=[
      '---\nconfig:\n  themeCSS: \'& { background-image:url("https://example.invalid/synthetic-resource"); }\'\n---\n',
      '%%{init: {"themeCSS":"& { background-image:url(https://example.invalid/synthetic-resource); }"}}%%\n',
    ];
    const failures=[];
    for(const prefix of prefixes){
      try{await window.mermaidQualification.renderSource('resource-control',prefix+source,'default');failures.push('unexpected success');}
      catch(error){failures.push(String(error));}
    }
    return failures;
  });
  expect(errors).toHaveLength(2);
  for(const error of errors)expect(error).toMatch(/configuration\/frontmatter/);
  expect(await page.locator('#diagram-viewport').innerHTML()).toBe(before);
  expect(externalRequests).toEqual([]);
});
