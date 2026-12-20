import {test,expect} from '@playwright/test';
import {readFile} from 'node:fs/promises';
import {wrappedTextMatches} from '../helpers/wrapped-text.mjs';
const directory=new URL('../../examples/canonical/',import.meta.url);
const fixtures=['faulttree_shared.json','faulttree_partial.json'];
test.beforeEach(async({page,baseURL},testInfo)=>{
 await page.route('**/*',async route=>{
  if(new URL(route.request().url()).origin!==new URL(baseURL).origin)throw new Error('Unexpected external request');
  await route.continue();
 });
 await page.goto('/');await page.evaluate(()=>window.mermaidQualification.ready);
 await page.evaluate(()=>window.canonicalQualification.ready);
 if(testInfo.project.name==='chromium-css-zoom-200')await page.evaluate(()=>{document.documentElement.style.zoom='2';});
});
for(const filename of fixtures)for(const theme of ['default','dark'])
 test(filename+' preserves typed gates, shared references and complete '+theme+' readings',async({page},testInfo)=>{
  const view=JSON.parse(await readFile(new URL(filename,directory),'utf8'));
  const returned=await page.evaluate(async({filename,theme})=>window.canonicalQualification.renderFixture(filename,theme),{filename,theme});
  expect(returned).toEqual(view);
  const svg=page.locator('#diagram-viewport > svg'),model=view.reading.render_model;
  await expect(svg).toHaveAccessibleName(/\S/u);
  await expect(svg).toHaveAttribute('role','graphics-document document');
  await expect(svg.locator('[data-node-id]')).toHaveCount(model.nodes.length);
  await expect(svg.locator('[data-edge-id]')).toHaveCount(model.edges.length);
  const gateContrast=[];
  for(const binding of view.reading.bindings){
   const item=svg.locator('[data-node-id="'+binding.id+'"]');
   await expect(item).toHaveAttribute('data-node-type',binding.kind);
   const spans=await item.locator('text').nth(1).locator('tspan').allTextContents();
   expect(wrappedTextMatches(spans,binding.display_label)).toBe(true);
   expect(await item.getAttribute('aria-label')).toContain(binding.display_label);
   if(binding.kind==='and'||binding.kind==='or'){
    await expect(item.locator('[data-gate]')).toHaveAttribute('data-gate',binding.kind.toUpperCase());
    // The gate is a filled path; generic rectangular-carrier checks cannot
    // substitute for contrast against this actual rendered surface.
    const contrasts=await item.evaluate(element=>{
     const gate=element.querySelector('path[data-gate]');
     if(!gate)throw new Error('Missing gate surface');
     const luminance=colour=>{
      const match=colour.match(/^rgba?\((\d+)[, ]+(\d+)[, ]+(\d+)/u);
      if(!match)throw new Error('Expected computed RGB colour');
      return match.slice(1).map(Number).map(c=>c/255).map(c=>c<=.04045?c/12.92:((c+.055)/1.055)**2.4)
       .reduce((sum,c,i)=>sum+c*[.2126,.7152,.0722][i],0);
     };
     const background=luminance(getComputedStyle(gate).fill);
     return [...element.querySelectorAll('text')].filter(text=>text.textContent.trim()).map(text=>{
      const foreground=luminance(getComputedStyle(text).fill);
      return(Math.max(foreground,background)+.05)/(Math.min(foreground,background)+.05);
     });
    });
    expect(contrasts.length).toBeGreaterThan(0);
    for(const contrast of contrasts)expect(contrast).toBeGreaterThanOrEqual(4.5);
    gateContrast.push({id:binding.id,kind:binding.kind,contrasts});
   }
   if(binding.kind==='basic')await expect(item.locator('ellipse')).toHaveCount(1);
   if(binding.kind==='undeveloped')await expect(item.locator('polygon')).toHaveCount(1);
  }
  for(const edge of view.reading.relationships){
   expect(edge.kind).toBe('decomposition');
   const item=svg.locator('[data-edge-id="'+edge.id+'"]');
   await expect(item).toHaveAttribute('data-from',edge.from_id);
   await expect(item).toHaveAttribute('data-to',edge.to_id);
   await expect(item.locator('path[marker-end]')).toHaveCount(0);
   expect(await item.getAttribute('aria-label')).toContain(edge.meaning);
   expect(wrappedTextMatches(await item.locator('text.edge-label tspan').allTextContents(),edge.meaning+' | status: '+edge.status)).toBe(true);
  }
  if(filename==='faulttree_shared.json'){
   expect(model.nodes).toHaveLength(9);expect(model.edges).toHaveLength(9);
   const shared=model.nodes.filter(n=>model.edges.filter(e=>e.to===n.id).length>1);
   expect(shared).toHaveLength(1);expect(shared[0].type).toBe('basic');
   await expect(svg.locator('[data-node-id="'+shared[0].id+'"]')).toHaveCount(1);
   await expect(svg.locator('[data-edge-id][data-to="'+shared[0].id+'"]')).toHaveCount(2);
  }else{expect(model.nodes).toHaveLength(4);expect(model.edges).toHaveLength(3);}
  expect(JSON.parse(await svg.locator('desc[data-canonical-view]').textContent())).toEqual(view);
  const metadata=JSON.parse(await svg.locator('desc[data-source-metadata]').textContent());
  expect(metadata.source).toEqual(model);expect(metadata.analysis).toEqual({});
  await expect(page.locator('#source-declarations')).toHaveText(view.mermaid);
  await page.locator('#reading-details summary').click();
  await expect(page.locator('#reading-alternative')).toContainText(JSON.stringify(JSON.parse(view.reading_json),null,2));
  for(const limitation of view.limitations)await expect(page.locator('#reading-alternative')).toContainText(limitation);
  const viewport=page.getByRole('region',{name:'faulttree — diagram viewport'});
  await viewport.focus();await expect(viewport).toBeFocused();
  await page.keyboard.press('Tab');await expect(page.locator('#reading-details summary')).toBeFocused();
  await expect(svg.locator('script,foreignObject,image,a')).toHaveCount(0);
  expect(gateContrast).toHaveLength(filename==='faulttree_shared.json'?3:1);
  await testInfo.attach(filename+'-'+theme+'-source-receipt',{body:JSON.stringify({view_fingerprint:view.view_fingerprint,nodes:model.nodes.length,edges:model.edges.length,analysis:metadata.analysis,gateContrast},null,2),contentType:'application/json'});
  // The common canonical suite independently measures live text geometry,
  // clipping, collisions, contrast, page overflow and exact export/re-import.
 });
