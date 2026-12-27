import { attachRender } from '../helpers/attach-render.mjs';
import { visibleText } from '../helpers/wrapped-text.mjs';
import { test, expect } from '@playwright/test';
import { readFile, readdir } from 'node:fs/promises';
import { createHash } from 'node:crypto';

const directory = new URL('../../examples/canonical/', import.meta.url);
const names = await readdir(directory);
const fixtures = names.filter(name=>/^[a-z][a-z0-9_-]*\.json$/u.test(name)).sort();
for (const name of ['action_traceability.json','five_whys.json']) if (!fixtures.includes(name)) throw new Error(`Required Python-produced canonical fixture is missing: ${name}`);
const sha = text => createHash('sha256').update(text).digest('hex');

test.beforeEach(async ({page,baseURL}, testInfo)=>{
  await page.route('**/*',async route=>{
    if(new URL(route.request().url()).origin!==new URL(baseURL).origin) throw new Error('Unexpected external request');
    await route.continue();
  });
  await page.goto('/');
  await page.evaluate(()=>window.mermaidQualification.ready);
  await page.evaluate(()=>window.canonicalQualification.ready);
  if(testInfo.project.name==='chromium-css-zoom-200') await page.evaluate(()=>{document.documentElement.style.zoom='2';});
});

async function measure(page) {
  return page.locator('#diagram-viewport > svg').evaluate(svg=>{
    const viewBox=svg.viewBox.baseVal;
    const screen=svg.getScreenCTM();
    if(!screen)throw new Error('Missing live SVG transform');
    const inverse=screen.inverse();
    const bounds=element=>{
      const box=element.getBBox(), matrix=element.getScreenCTM();
      if(!matrix)throw new Error('Missing live element transform');
      const transform=inverse.multiply(matrix);
      const points=[[box.x,box.y],[box.x+box.width,box.y],[box.x,box.y+box.height],[box.x+box.width,box.y+box.height]].map(([x,y])=>new DOMPoint(x,y).matrixTransform(transform));
      return {x:Math.min(...points.map(p=>p.x)),y:Math.min(...points.map(p=>p.y)),right:Math.max(...points.map(p=>p.x)),bottom:Math.max(...points.map(p=>p.y))};
    };
    const luminance=colour=>{
      const match=colour.match(/^rgba?\((\d+)[, ]+(\d+)[, ]+(\d+)/u);
      if(!match)throw new Error('Expected computed RGB colour');
      return match.slice(1).map(Number).map(c=>c/255).map(c=>c<=.04045?c/12.92:((c+.055)/1.055)**2.4).reduce((s,c,i)=>s+c*[.2126,.7152,.0722][i],0);
    };
    const overall=svg.querySelector('[data-background]');
    if(!overall)throw new Error('Missing exported background');
    const backgrounds=[getComputedStyle(overall).fill];
    const texts=[...svg.querySelectorAll('text')].filter(e=>e.textContent.trim()).map(element=>{
      const container=element.closest('.node,.edgeLabel,[data-node-id],[data-edge-id]');
      const carrier=container?.querySelector('rect,polygon,ellipse,circle');
      const fill=carrier?getComputedStyle(carrier).fill:null;
      const surfaces=fill&&fill!=='none'?[...backgrounds,fill]:backgrounds;
      const foreground=getComputedStyle(element).fill;
      const foregroundL=luminance(foreground);
      const contrast=Math.min(...surfaces.map(bg=>{const b=luminance(bg);return(Math.max(foregroundL,b)+.05)/(Math.min(foregroundL,b)+.05);}));
      return {text:element.textContent,box:bounds(element),font:Number.parseFloat(getComputedStyle(element).fontSize),contrast};
    });
    const outside=texts.filter(({box:b})=>!Object.values(b).every(Number.isFinite)||b.x<viewBox.x-2||b.y<viewBox.y-2||b.right>viewBox.x+viewBox.width+2||b.bottom>viewBox.y+viewBox.height+2);
    const collisions=[];
    for(let a=0;a<texts.length;a++)for(let b=a+1;b<texts.length;b++){
      const x=texts[a].box,y=texts[b].box;
      if(Math.min(x.right,y.right)-Math.max(x.x,y.x)>2&&Math.min(x.bottom,y.bottom)-Math.max(x.y,y.y)>2)collisions.push([texts[a].text,texts[b].text]);
    }
    return {width:viewBox.width,height:viewBox.height,displayWidth:svg.getBoundingClientRect().width,
      texts:texts.length,minimumFont:Math.min(...texts.map(t=>t.font)),outside,collisions,
      lowContrast:texts.filter(t=>t.contrast<4.5),actualBrowserGeometry:true,geometryMocks:false};
  });
}

for(const fixture of fixtures)for(const theme of ['default','dark'])test(`canonical ${fixture} retains readable ${theme} source-bound SVG`,async({page,browser},testInfo)=>{
  const view=JSON.parse(await readFile(new URL(fixture,directory),'utf8'));
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  const returned=await page.evaluate(async({fixture,theme})=>window.canonicalQualification.renderFixture(fixture,theme),{fixture,theme});
  expect(returned).toEqual(view);
  const svg=page.locator('#diagram-viewport > svg');
  await expect(svg).toHaveAccessibleName(/\S/u);
  await expect(svg).toHaveAttribute('role','graphics-document document');
  await expect(svg.locator('script,foreignObject,iframe,image,a')).toHaveCount(0);
  const embedded=await svg.locator('desc[data-canonical-view]').textContent();
  expect(JSON.parse(embedded)).toEqual(view);
  const descriptionId=await svg.getAttribute('aria-describedby');
  await expect(svg.locator(`desc[id="${descriptionId}"]`)).toContainText(view.reading_json);
  if(view.method==='action_traceability') {
    const visible=await visibleText(svg.locator('text'));
    for(const marker of ['withdrawn: true','implemented','ineffective','contradicts','harm_detected']) expect(visible.join(' ')).toContain(marker);
  }
  if(view.method==='five_whys') {
    const visible=(await visibleText(svg.locator('text'))).join(' ');
    for(const marker of ['why question','further why question','q6','declared stop:','Competing account remains unresolved.','no supplied statement','withdrawn: true','contradicts']) expect(visible).toContain(marker);
    const normalise=text=>text.replace(/\s+/gu,' ').trim();
    const nodes=(await visibleText(svg.locator('.node'))).map(normalise);
    for(const question of view.reading.method_spec.questions) {
      const matched=nodes.filter(text=>text.includes(normalise(question.question)));
      expect(matched,`Complete visible question ${question.id}`).toHaveLength(1);
      if(question.stop_reason!==null) expect(matched[0]).toContain(normalise(`declared stop: ${question.stop_reason}`));
    }
  }
  await expect(page.locator('#source-declarations')).toHaveText(view.mermaid);
  await expect(page.locator('#reading-alternative')).toContainText(JSON.stringify(JSON.parse(view.reading_json), null, 2));
  await expect(page.locator('#reading-alternative')).toContainText(view.view_fingerprint);
  for(const limitation of view.limitations)await expect(page.locator('#reading-alternative')).toContainText(limitation);
  const report=await measure(page);
  const serialized=await svg.evaluate(node=>new XMLSerializer().serializeToString(node));
  await testInfo.attach('canonical-geometry-and-environment',{body:JSON.stringify({...report,fixture,theme,
    browser:browser.browserType().name(),browserVersion:browser.version(),viewport:page.viewportSize(),
    presentation:testInfo.project.metadata,view_fingerprint:view.view_fingerprint,
    source_sha256:sha(view.mermaid),svg_sha256:sha(serialized)},null,2),contentType:'application/json'});
  await attachRender(testInfo, 'canonical-svg', serialized, 'image/svg+xml');
  await attachRender(testInfo, 'canonical-viewport', await page.screenshot(), 'image/png');
  expect(report.texts).toBeGreaterThan(0);
  expect(report.minimumFont).toBeGreaterThanOrEqual(14);
  expect(report.displayWidth).toBeGreaterThanOrEqual(report.width-1);
  expect(report.outside).toEqual([]);
  expect(report.collisions).toEqual([]);
  expect(report.lowContrast).toEqual([]);
  expect(errors).toEqual([]);
  const pageWidth=await page.evaluate(()=>({actual:document.documentElement.scrollWidth,available:document.documentElement.clientWidth}));
  expect(pageWidth.actual).toBeLessThanOrEqual(pageWidth.available+1);
  // Re-import the exact exported SVG; require the same metadata and actual bounds.
  await svg.evaluate(node=>{
    const serialized=new XMLSerializer().serializeToString(node);
    const parsed=new DOMParser().parseFromString(serialized,'image/svg+xml');
    node.replaceWith(document.importNode(parsed.documentElement,true));
  });
  expect(await measure(page)).toEqual(report);
  expect(JSON.parse(await page.locator('desc[data-canonical-view]').textContent())).toEqual(view);
});

test('canonical payload tampering fails before replacing the mounted view',async({page})=>{
  await page.evaluate(name=>window.canonicalQualification.renderFixture(name,'default'),fixtures[0]);
  const before=await page.locator('#diagram-viewport').innerHTML();
  const messages=await page.evaluate(async()=>{
    const source=window.canonicalQualification.current;
    const failures=[];
    for(const field of ['mermaid','reading_json','method','record_fingerprint']){
      const changed=structuredClone(source);
      changed[field]+=' changed';
      try{await window.canonicalQualification.renderView(changed,'dark');failures.push('unexpected success');}
      catch(error){failures.push(String(error));}
    }
    return failures;
  });
  expect(messages).toHaveLength(4);
  for(const message of messages)expect(message).toMatch(/Canonical view/);
  expect(await page.locator('#diagram-viewport').innerHTML()).toBe(before);
});

test('canonical reading alternative is reachable by keyboard at every viewport',async({page})=>{
  await page.evaluate(name=>window.canonicalQualification.renderFixture(name,'default'),fixtures[0]);
  for(let i=0;i<4;i++)await page.keyboard.press('Tab');
  await expect(page.locator('#diagram-viewport')).toBeFocused();
  await expect(page.locator('#diagram-viewport')).toHaveAccessibleName(/diagram viewport/u);
  await page.keyboard.press('Tab');
  await expect(page.locator('#reading-details summary')).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.locator('#reading-alternative')).toBeVisible();
});
