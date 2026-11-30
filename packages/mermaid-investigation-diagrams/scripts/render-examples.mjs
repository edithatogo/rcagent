import { readFile, readdir, mkdir, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { JSDOM } from 'jsdom';
import { registerInvestigationDiagrams } from '../dist/index.js';

const dom = new JSDOM('<!doctype html><html><body></body></html>');
globalThis.window = dom.window;
globalThis.document = dom.window.document;
globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
const {default:mermaid} = await import('mermaid');
await registerInvestigationDiagrams(mermaid);
const files=(await readdir(new URL('../examples/',import.meta.url))).filter(name=>/^[a-z][a-z0-9-]*\.mmd$/.test(name)).sort();
if(!files.length)throw new Error('No executable diagram examples found');
const output=new URL('../artifacts/',import.meta.url);
await mkdir(output,{recursive:true});
const hash=value=>createHash('sha256').update(value).digest('hex');
const manifest=[];
for(const name of files){
  const source=await readFile(new URL(`../examples/${name}`,import.meta.url),'utf8');
  for(const theme of ['default','dark']){
    mermaid.initialize({startOnLoad:false,securityLevel:'strict',theme});
    const parsed=await mermaid.parse(source);
    const {svg}=await mermaid.render(`fixture-${name.slice(0,-4)}-${theme}`,source);
    const doc=new JSDOM(svg,{contentType:'image/svg+xml'}).window.document;
    if(doc.querySelector('script,foreignObject,image,a'))throw new Error(`Unexpected executable/external element: ${name}`);
    const target=`${name.slice(0,-4)}.${theme}.svg`;
    await writeFile(new URL(target,output),svg);
    manifest.push({source:name,theme,diagramType:parsed.diagramType,source_sha256:hash(source),svg:target,svg_sha256:hash(svg),viewBox:doc.documentElement.getAttribute('viewBox'),actualMermaidRender:true,geometryMocks:false});
  }
}
const packageVersion=JSON.parse(await readFile(new URL('../node_modules/mermaid/package.json',import.meta.url),'utf8')).version;
await writeFile(new URL('render-manifest.json',output),JSON.stringify({mermaid:packageVersion,node:process.version,dom:'jsdom 31.0.1',browserQualification:false,renders:manifest},null,2)+'\n');
console.log(`${manifest.length} actual Mermaid SVG renders; manifest: artifacts/render-manifest.json`);
