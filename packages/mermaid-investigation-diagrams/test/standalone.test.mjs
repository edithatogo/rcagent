import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile, readdir } from 'node:fs/promises';
import { JSDOM } from 'jsdom';
import { assertStandaloneDiagramSource, assertStandaloneSvg, renderStandaloneInvestigationDiagram, registerInvestigationDiagrams, LIMITS } from '../dist/index.js';

const dom=new JSDOM('<!doctype html><html><body></body></html>');
globalThis.window=dom.window;globalThis.document=dom.window.document;globalThis.CSSStyleSheet=dom.window.CSSStyleSheet;
const {default:mermaid}=await import('mermaid');
await registerInvestigationDiagrams(mermaid);
const namespace='http://www.w3.org/2000/svg';
const parse=value=>new dom.window.DOMParser().parseFromString(value,'image/svg+xml');
const documentFor=body=>parse(`<svg xmlns="${namespace}"><defs><marker id="arrow"><path d="M 0 0 L 1 1"/></marker></defs>${body}</svg>`);

for(const [name,source] of [
 ['frontmatter','---\nconfig:\n themeCSS: url(https://example.invalid/)\n---\nfram-beta'],
 ['indented frontmatter',' \n\t---\nconfig: {}\n---\nfram-beta'],
 ['directive','%%{init: {"themeCSS":"external"}}%%\nfram-beta'],
 ['whitespace directive','%% \n {INIT: {}}%%\nfram-beta'],
 ['embedded directive','fram-beta\nnode n function "%%{init: {}}%%"'],
]) test(`standalone source rejects ${name} before Mermaid processes it`,()=>{
 assert.throws(()=>assertStandaloneDiagramSource(source),/configuration\/frontmatter/);
});

test('standalone source bounds and extension identity do not restrict literal metadata',()=>{
 assert.throws(()=>assertStandaloneDiagramSource('x'.repeat(LIMITS.sourceBytes+1)),/Invalid or oversized/);
 assert.throws(()=>assertStandaloneDiagramSource('fram-beta\n\ud800'),/Invalid or oversized/);
 assert.throws(()=>assertStandaloneDiagramSource(7),/Invalid or oversized/);
 assert.throws(()=>assertStandaloneDiagramSource('flowchart TD\na-->b'),/registered investigation extension/);
 assertStandaloneDiagramSource('%% Plain comment\nfram-beta\ntitle "---"\nnode n function "https://example.org/literal"');
});

for(const [name,body] of [
 ['external CSS URL','<style>rect { fill: url(https://example.invalid/a.svg#paint) }</style>'],
 ['mixed-case CSS URL','<style>rect { fill: UrL("HTTPS://example.invalid/a.svg#paint") }</style>'],
 ['escaped CSS function','<style>rect { fill: u\\72l(https://example.invalid/a) }</style>'],
 ['escaped import','<style>@\\69mport "https://example.invalid/a.css";</style>'],
 ['commented CSS token','<style>rect { fill: u/**/rl(https://example.invalid/a) }</style>'],
 ['line-continuation CSS token','<style>rect { fill: u\\\nrl(https://example.invalid/a) }</style>'],
 ['import string','<style>@IMPORT "https://example.invalid/a.css";</style>'],
 ['font face','<style>@FoNt-FaCe { font-family: remote; src: url(https://example.invalid/font.woff) }</style>'],
 ['image-set string','<style>rect { background-image: image-set("https://example.invalid/a.png" 1x) }</style>'],
 ['prefixed image-set','<style>rect { background-image: -webkit-image-set("https://example.invalid/a.png" 1x) }</style>'],
 ['relative URL','<path fill="url(other.svg#paint)"/>'],
 ['protocol-relative URL','<path style="fill:url(//example.invalid/a.svg#paint)"/>'],
 ['data URL','<path fill="url(data:image/svg+xml;base64,PHN2Zy8+)"/>'],
 ['encoded XML URL','<path fill="url(&#104;ttps://example.invalid/a)"/>'],
 ['missing fragment','<path marker-end="url(#missing)"/>'],
 ['external href','<g href="https://example.invalid/a"/>'],
 ['namespaced href','<g xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="https://example.invalid/a"/>'],
 ['foreign object','<foreignObject><div xmlns="http://www.w3.org/1999/xhtml">Text</div></foreignObject>'],
 ['image','<image href="https://example.invalid/a.png"/>'],
 ['script','<script>unexpected()</script>'],
 ['event attribute','<g OnLoad="unexpected()"/>'],
 ['base URL','<g xml:base="https://example.invalid/"/>'],
 ['animation assignment','<set attributeName="href" to="https://example.invalid/"/>'],
 ['unknown attribute','<g src="https://example.invalid/"/>'],
]) test(`standalone SVG rejects ${name}`,()=>{
 assert.throws(()=>assertStandaloneSvg(documentFor(body)),/Standalone SVG/);
});

test('standalone SVG rejects malformed documents and document-level resource instructions',()=>{
 for(const text of [
  '<svg>', '<html/>',
  `<!DOCTYPE svg><svg xmlns="${namespace}"/>`,
  `<?xml-stylesheet href="https://example.invalid/a.css"?><svg xmlns="${namespace}"/>`,
 ]) assert.throws(()=>assertStandaloneSvg(parse(text)),/Standalone output/);
});

test('standalone SVG retains local marker fragments and literal evidence without treating text as CSS',()=>{
 const doc=documentFor(`<style>path { marker-end: URL('#arrow') }</style><path marker-end="url(#arrow)" style="marker-start:url(&quot;#arrow&quot;)"/><desc>https://example.org/evidence @import url(explained-as-text)</desc><text aria-label="https://example.org/literal" data-source="url(literal)">Literal &lt;script&gt; text</text>`);
 assertStandaloneSvg(doc);
 assert.equal(doc.querySelector('path[marker-end]').getAttribute('marker-end'),'url(#arrow)');
 assert.match(doc.querySelector('desc').textContent,/https:\/\/example.org\/evidence/);
});

test('standalone SVG admits the pinned native renderer text styles without changing text',()=>{
 const doc=documentFor('<text font-style="normal"><tspan><tspan class="text-inner-tspan" font-style="normal" font-weight="normal">Supplied account:</tspan><tspan class="text-inner-tspan" font-style="italic" font-weight="normal"> unresolved</tspan></tspan></text>');
 const before=new dom.window.XMLSerializer().serializeToString(doc);
 assertStandaloneSvg(doc);
 assert.equal(doc.querySelector('text').textContent,'Supplied account: unresolved');
 assert.deepEqual([...doc.querySelectorAll('.text-inner-tspan')].map(n=>n.getAttribute('font-style')),['normal','italic']);
 assert.equal(new dom.window.XMLSerializer().serializeToString(doc),before);
});

test('native text-style admission remains limited to supported values and text elements',()=>{
 for(const body of ['<text font-style="bold">Account</text>','<tspan font-style="oblique">Account</tspan>','<rect font-style="italic"/>']) {
  assert.throws(()=>assertStandaloneSvg(documentFor(body)),/unsupported font-style declaration/);
 }
 assert.throws(()=>assertStandaloneSvg(documentFor('<text unsupported-presentation="normal">Account</text>')),/unsupported attribute: unsupported-presentation/);
});

test('unsupported generated element diagnostics identify the tag without its contents',()=>{
 const doc=documentFor('<metadata>Private diagnostic content must not appear in the error</metadata>');
 assert.throws(()=>assertStandaloneSvg(doc),{message:'Standalone SVG contains an unsupported or executable element: metadata'});
});

test('actual Mermaid output from both themes passes the supplied standalone boundary for every extension',async()=>{
 const examples=new URL('../examples/',import.meta.url);
 const names=(await readdir(examples)).filter(name=>name.endsWith('.mmd')).sort();
 assert.equal(names.length,12);
 for(const name of names){
  const source=await readFile(new URL(name,examples),'utf8');
  for(const theme of ['default','dark']){
   const result=await renderStandaloneInvestigationDiagram(mermaid,`standalone-${name.slice(0,-4)}-${theme}`,source,theme);
   assert.equal(result.diagramType,`rcagent-${name.slice(0,-4)}`);
   assertStandaloneSvg(parse(result.svg));
  }
 }
});

test('standalone wrapper checks renderer identity, malformed output and fixed host options',async()=>{
 const source=await readFile(new URL('../examples/bowtie.mmd',import.meta.url),'utf8');
 await assert.rejects(()=>renderStandaloneInvestigationDiagram(mermaid,'bad id',source),/ID or theme/);
 await assert.rejects(()=>renderStandaloneInvestigationDiagram(mermaid,'valid',source,'custom'),/ID or theme/);
 for(const parsed of [false,{diagramType:'flowchart'}]){
  const wrong={initialize(){},async parse(){return parsed;},async render(){throw new Error('render must not run');}};
  await assert.rejects(()=>renderStandaloneInvestigationDiagram(wrong,'valid',source),/registered investigation extension/);
 }
 const malicious={initialize(){},async parse(){return {diagramType:'rcagent-bowtie'};},async render(){return {svg:`<!DOCTYPE svg><svg xmlns="${namespace}"/>`};}};
 await assert.rejects(()=>renderStandaloneInvestigationDiagram(malicious,'valid',source),/document types/);
});
