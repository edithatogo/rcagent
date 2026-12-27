import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { JSDOM } from 'jsdom';
import { validateCanonicalView, canonicalSourceKind, renderCanonicalView } from '../dist/canonical-view.js';
import { registerInvestigationDiagrams } from '../dist/index.js';

const dom = new JSDOM('<!doctype html><html><body></body></html>');
globalThis.window = dom.window; globalThis.document = dom.window.document; globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
const { default: mermaid } = await import('mermaid');
await registerInvestigationDiagrams(mermaid);
const hash = text => 'sha256:' + createHash('sha256').update(text).digest('hex');
function bind(changes = {}) {
  const reading_json = '{"assertion":"hypothesis","quantity":1.0,"tiny":1e-09,"source_id":"syn-source"}';
  const view = {schema_version:'investigation-view-1',method:'action-traceability',profile:'source-linked-1',
    record_fingerprint:hash('record'),input_fingerprint:hash('input'),data_class:'generated_synthetic',
    mermaid:'flowchart TB\naccTitle: Synthetic investigation\nn0["Candidate finding"]\nn1["Action proposed"]\nn0 -. "supplied support" .-> n1',
    reading:JSON.parse(reading_json),reading_json,limitations:['Supplied declarations only.'],...changes};
  const envelope = Object.fromEntries(Object.keys(view).sort().filter(key=>!['reading','view_fingerprint'].includes(key)).map(key=>[key,view[key]]));
  view.view_fingerprint = hash(JSON.stringify(envelope));
  return view;
}
const safeSvg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 200"><rect width="500" height="200" fill="#fff"/><text x="20" y="30">Synthetic candidate</text></svg>';
// This stub tests adapter plumbing only. Real layout and accessibility belong to hosted Chromium.
function renderer(svg = safeSvg, diagramType = 'flowchart-v2') {
  return {options:null,initialize(options){this.options=options;},async parse(){return {diagramType};},async render(){return {svg};}};
}

test('digest binds exact Python reading serialization, source, identity and limitations', async () => {
  const original = bind();
  const checked = await validateCanonicalView(original);
  assert.deepEqual(checked,original);
  assert.notEqual(checked,original);
  assert.equal(checked.reading_json.includes('1.0'),true);
  assert.equal(checked.reading_json.includes('1e-09'),true);
  checked.reading.assertion = 'finding';
  assert.equal(original.reading.assertion,'hypothesis');
  for (const field of ['mermaid','method','profile','record_fingerprint','input_fingerprint','limitations']) {
    const changed=structuredClone(original);
    if (field==='limitations') changed[field].push('Changed');
    else if(field.endsWith('fingerprint')) changed[field]=hash('changed');
    else changed[field]+=' changed';
    await assert.rejects(()=>validateCanonicalView(changed),/fingerprint mismatch/);
  }
  const changed=structuredClone(original);changed.reading.assertion='finding';
  await assert.rejects(()=>validateCanonicalView(changed),/reading and reading_json differ/);
  const invalid=structuredClone(original);invalid.reading_json='{"assertion":"finding"}';
  await assert.rejects(()=>validateCanonicalView(invalid),/reading and reading_json differ/);
});

for(const [name,changes,pattern] of [
 ['unknown fields',{extra:true},/fields/],['real data',{data_class:'clinical'},/data class/],
 ['unsupported schema',{schema_version:'other'},/schema/],['blank method',{method:''},/method/],
 ['bad identity',{record_fingerprint:'missing'},/fingerprint/],['array reading',{reading:[]},/reading/],
 ['missing limitation text',{limitations:['']},/limitations/],['invalid JSON',{reading_json:'{broken'},/reading_json/],
 ['unicode surrogate',{method:'\ud800'},/invalid/],['nonfinite reading',{reading:{value:Infinity}},/nonfinite/],
]) test(`canonical payload rejects ${name}`,async()=>{
  await assert.rejects(()=>validateCanonicalView(bind(changes)),pattern);
});

test('depth, cycles, non-JSON values and source/payload size are bounded',async()=>{
  await assert.rejects(()=>validateCanonicalView(null),/fields/);
  await assert.rejects(()=>validateCanonicalView(bind({reading:{x:()=>0}})),/ordinary JSON/);
  const cycle=bind();cycle.reading.self=cycle.reading;
  await assert.rejects(()=>validateCanonicalView(cycle),/cyclic/);
  let nested={};for(let i=0;i<34;i++)nested={nested};
  await assert.rejects(()=>validateCanonicalView(bind({reading:nested})),/nesting/);
  await assert.rejects(()=>validateCanonicalView(bind({mermaid:'x'.repeat(262_145)})),/source/);
  await assert.rejects(()=>validateCanonicalView(bind({reading_json:'x'.repeat(2*1024*1024+1)})),/oversized/);
  await assert.rejects(()=>validateCanonicalView(bind({reading:{x:'a'.repeat(1_100_000)},reading_json:JSON.stringify({x:'a'.repeat(1_100_000)})})),/byte limit/);
});

test('source profile accepts native flowchart and existing extensions only',()=>{
  assert.equal(canonicalSourceKind('%% Plain comment\nflowchart TB\nn0["Declared"]'),'flowchart');
  assert.equal(canonicalSourceKind('bowtie-beta\ntitle "Synthetic"'),'extension');
  assert.equal(canonicalSourceKind('bpmn-beta LR'),'extension');
  for(const source of ['sequenceDiagram','flowchart invalid','---\nconfig: {}\n---\nflowchart TB',
    'flowchart TB\n%%{init: {}}%%','flowchart TB\nclick a href "https://example.invalid/"',
    'flowchart TB\nstyle a fill:red','flowchart TB\nclassDef custom fill:red',
    'flowchart TB\nlinkStyle 0 stroke:red','flowchart TB\na@{img:"https://example.invalid/"}',
    'flowchart TB\na["<img src=x>"]','flowchart TB\na["`markdown`"]']) {
    assert.throws(()=>canonicalSourceKind(source),/Canonical view/);
  }
});

test('registered extension labels keep ordinary directive words inside JSON strings',()=>{
  const label = 'Supplied notes; style observations; "quoted account" remains uncertain.';
  const source = 'seips-beta\noption mode=as_done\nnode n0 person ' + JSON.stringify(label);
  assert.equal(canonicalSourceKind(source), 'extension');
  // Styling declarations outside the literal label remain outside this profile.
  assert.throws(()=>canonicalSourceKind(source + '\nstyle n0 fill:red'), /Canonical view/);
  assert.throws(()=>canonicalSourceKind(source + '; style n0 fill:red'), /Canonical view/);
});

test('native adapter pins safe config, retains complete reading and intrinsic SVG dimensions',async()=>{
  const engine=renderer();
  const view=bind();
  const result=await renderCanonicalView(engine,'canonical-test',view,'dark');
  assert.equal(result.diagramType,'flowchart-v2');
  assert.equal(engine.options.securityLevel,'strict');
  assert.equal(engine.options.htmlLabels,false);
  assert.equal(engine.options.flowchart.htmlLabels,false);
  assert.equal(engine.options.flowchart.useMaxWidth,false);
  assert.equal(engine.options.themeCSS,'');
  const svg=new dom.window.DOMParser().parseFromString(result.svg,'image/svg+xml').documentElement;
  assert.equal(svg.getAttribute('width'),'500');
  assert.equal(svg.getAttribute('height'),'200');
  assert.equal(svg.getAttribute('role'),'graphics-document document');
  assert.equal(svg.getAttribute('aria-labelledby'),'canonical-test-canonical-title');
  assert.match(svg.querySelector('title').textContent,/generated synthetic/);
  assert.deepEqual(JSON.parse(svg.querySelector('desc[data-canonical-view]').textContent),view);
  assert.equal(svg.querySelectorAll('script,foreignObject,image,a').length,0);
  assert.deepEqual(view,bind());
});

test('classic native views discard only their two unused Mermaid shadow definitions',async()=>{
  const shadow = id => `<defs><filter id="${id}"><feDropShadow dx="4" dy="4"/></filter></defs>`;
  const withDefs = defs => renderer(safeSvg.replace('</svg>', defs + '</svg>'));
  const engine = withDefs(shadow('chart-drop-shadow') + shadow('chart-drop-shadow-small'));
  const {svg} = await renderCanonicalView(engine,'chart',bind());
  assert.equal(engine.options.look,'classic');
  assert.doesNotMatch(svg,/<filter|<feDropShadow/);
  assert.match(svg,/Synthetic candidate/);
  await assert.rejects(()=>renderCanonicalView(withDefs(shadow('other-drop-shadow')),'chart',bind()),/element: filter/);
  await assert.rejects(()=>renderCanonicalView(withDefs(shadow('chart-drop-shadow') + '<rect fill="url(#chart-drop-shadow)"/>'),'chart',bind()),/unresolved local resource/);
});

test('native labels preserve literal punctuation split across lines without parsing markup',async()=>{
  const text = '<tspan>State&amp;#5</tspan><tspan><tspan>8; &amp;#60;word&amp;#62; &amp;#38;#65;</tspan></tspan>';
  const engine = renderer(safeSvg.replace('Synthetic candidate',text));
  const {svg} = await renderCanonicalView(engine,'literal',bind(),'dark');
  const doc = new dom.window.DOMParser().parseFromString(svg,'image/svg+xml');
  assert.equal(engine.options.themeVariables.useGradient,false);
  assert.equal(doc.querySelector('text').textContent,'State: <word> &#65;');
  assert.equal(doc.querySelectorAll('tspan').length,3);
  assert.equal(doc.querySelector('word'),null);
  for (const code of ['0','55296','1114112']) {
    const invalid = renderer(safeSvg.replace('Synthetic candidate','&amp;#'+code+';'));
    await assert.rejects(()=>renderCanonicalView(invalid,'invalid',bind()),/invalid native label entity/);
  }
});

test('native wrapper rejects forged identity and malformed or unsafe renderer output',async()=>{
  await assert.rejects(()=>renderCanonicalView(renderer(),'bad id',bind()),/ID or theme/);
  await assert.rejects(()=>renderCanonicalView(renderer(),'valid',bind(),'custom'),/ID or theme/);
  await assert.rejects(()=>renderCanonicalView(renderer(safeSvg,'timeline'),'valid',bind()),/parser identity/);
  for(const svg of ['<svg>','<!DOCTYPE svg>'+safeSvg,safeSvg.replace('0 0 500 200','0 0 NaN 200'),
    safeSvg.replace('</svg>','<image href="https://example.invalid/image"/></svg>'),
    safeSvg.replace('</svg>','<script>untrusted()</script></svg>')]) {
    await assert.rejects(()=>renderCanonicalView(renderer(svg),'valid',bind()),/Canonical view|Standalone SVG/);
  }
});

test('existing extension rendering is delegated to the safe standalone wrapper',async()=>{
  const source=await readFile(new URL('../examples/bowtie.mmd',import.meta.url),'utf8');
  const result=await renderCanonicalView(mermaid,'canonical-extension',bind({mermaid:source}));
  assert.equal(result.diagramType,'rcagent-bowtie');
  const svg=new dom.window.DOMParser().parseFromString(result.svg,'image/svg+xml');
  assert.ok(svg.querySelector('desc[data-source-metadata="true"]'));
  assert.ok(svg.querySelector('desc[data-canonical-view="true"]'));
  assert.deepEqual(JSON.parse(svg.querySelector('desc[data-canonical-view]').textContent),result.view);
});

test('real pinned Mermaid parser accepts the generated native source',async()=>{
  mermaid.initialize({startOnLoad:false,securityLevel:'strict',flowchart:{htmlLabels:false}});
  const result=await mermaid.parse(bind().mermaid);
  assert.equal(result.diagramType,'flowchart-v2');
});


test('Python-produced canonical fixture validates with exact source and numeric identity', async () => {
  const fixture = JSON.parse(await readFile(new URL('../examples/canonical/action_traceability.json', import.meta.url), 'utf8'));
  assert.deepEqual(await validateCanonicalView(fixture), fixture);
  for (const value of [Number.MAX_SAFE_INTEGER + 1, -0]) {
    await assert.rejects(() => validateCanonicalView(bind({reading:{value},reading_json:JSON.stringify({value})})), /numeric fidelity/);
  }
});

test('caller mutation after validation starts cannot alter its checked snapshot', async () => {
  const original=bind();
  const expected=structuredClone(original);
  const pending=validateCanonicalView(original);
  original.method='changed after snapshot';
  original.reading.assertion='finding';
  assert.deepEqual(await pending, expected);
});

test('exported accessible description carries the complete source-bound reading', async () => {
  const view=bind();
  const result=await renderCanonicalView(renderer(),'canonical-readable-export',view);
  const document=new dom.window.DOMParser().parseFromString(result.svg,'image/svg+xml');
  const id=document.documentElement.getAttribute('aria-describedby');
  const description=document.getElementById(id).textContent;
  assert.ok(description.includes(view.reading_json));
  assert.ok(description.includes(view.mermaid));
  assert.ok(description.includes('do not demonstrate causation'));
});


test('native consumer applies the same explicit graph budgets as the producer', () => {
  const nodes=Array.from({length:160},(_,index)=>'n'+index+'["Declared"]');
  assert.equal(canonicalSourceKind('flowchart TB\n'+nodes.join('\n')),'flowchart');
  assert.throws(()=>canonicalSourceKind('flowchart TB\n'+[...nodes,'n160["Over bound"]'].join('\n')),/node or edge bounds/);
  const prefix='flowchart TB\nn0["A"]\nn1["B"]\n';
  const edge='n0 -. "declared" .-> n1\n';
  assert.equal(canonicalSourceKind(prefix+edge.repeat(256)),'flowchart');
  assert.throws(()=>canonicalSourceKind(prefix+edge.repeat(257)),/node or edge bounds/);
  assert.throws(()=>canonicalSourceKind('flowchart TB\nn0["A"]\nn0 -. "declared" .-> n1'),/undeclared/);
});


// Generated native labels use the same literal alphabet as the Python producer.
// Colons are entities because pinned Mermaid's preprocessor otherwise rewrites
// ordinary text containing a style-like word followed by punctuation.
const literal = label => [...label].map(char => /^[\p{L}\p{N} .,;_/?()-]$/u.test(char)
  ? char : '#' + char.codePointAt(0) + ';').join('');
const ishikawa = 'ishikawa-beta\n  ' + literal('problem: Synthetic delay') +
  '\n  ' + literal('category: Work') + '\n    ' + literal('factor: f1 | candidate') + '\n';

test('native Ishikawa admits only the bounded generated indentation and literal profile', () => {
  assert.equal(canonicalSourceKind(ishikawa), 'ishikawa');
  const nested = ishikawa + '      ' + literal('factor: f2 | unknown') +
    '\n  ' + literal('category: Setting') + '\n    ' + literal('factor: f1 | candidate') + '\n';
  assert.equal(canonicalSourceKind(nested), 'ishikawa');
  const prefix = 'ishikawa-beta\n  Problem\n  Category\n';
  assert.equal(canonicalSourceKind(prefix + '    Declared\n'.repeat(158)), 'ishikawa');
  assert.throws(() => canonicalSourceKind(prefix + '    Declared\n'.repeat(159)), /bounded generated tree/);
  assert.equal(canonicalSourceKind(prefix + '    ' + 'a'.repeat(4096)), 'ishikawa');
  assert.throws(() => canonicalSourceKind(prefix + '    ' + 'a'.repeat(4097)), /text bounds/);
  for (const source of [
    'ishikawa-beta', 'ishikawa-beta\n  Only root',
    'ishikawa-beta\nRoot\n  Category', 'ishikawa-beta\n   Root\n  Category',
    'ishikawa-beta\n  Root\n    Category', prefix + '        Skipped parent',
    prefix + '\tTabbed', prefix + '\n    Blank interior', prefix.replaceAll('\n', '\r\n'),
    prefix + '    "Unencoded quotes"', prefix + '    Raw & punctuation',
    prefix + '    Raw:colon', prefix + '    #x20;', prefix + '    #01;',
    prefix + '    #1114112;', prefix + '    #55296;', prefix + '    #1;',
    prefix + '    %% comment', prefix + '    <label>', prefix + '    @{}',
    prefix + '    style x fill:red', '%% comment\n' + ishikawa,
  ]) assert.throws(() => canonicalSourceKind(source), /Canonical view/);
});

test('native Ishikawa adapter reuses strict export, exact reading and intrinsic dimensions', async () => {
  const view = bind({method:'ishikawa',profile:'ishikawa-exploratory-1',mermaid:ishikawa});
  for (const theme of ['default','dark']) {
    const engine = renderer(safeSvg, 'ishikawa');
    const result = await renderCanonicalView(engine, 'canonical-ishikawa-' + theme, view, theme);
    assert.equal(result.diagramType, 'ishikawa');
    assert.equal(engine.options.securityLevel, 'strict');
    assert.equal(engine.options.look, 'classic');
    assert.equal(engine.options.fontSize, 16);
    assert.equal(engine.options.ishikawa.useMaxWidth, false);
    assert.equal(engine.options.ishikawa.diagramPadding, 24);
    assert.equal(engine.options.themeVariables.mainBkg, theme === 'dark' ? '#172554' : '#eff6ff');
    const document = new dom.window.DOMParser().parseFromString(result.svg, 'image/svg+xml');
    assert.ok(document.querySelector('[data-background="canonical"]'));
    assert.equal(document.documentElement.getAttribute('width'), '500');
    assert.equal(document.documentElement.getAttribute('height'), '200');
    assert.deepEqual(JSON.parse(document.querySelector('desc[data-canonical-view]').textContent), view);
    assert.ok(document.getElementById(document.documentElement.getAttribute('aria-describedby')).textContent.includes(view.reading_json));
  }
  await assert.rejects(() => renderCanonicalView(renderer(), 'wrong-native-identity', view), /parser identity/);
});

async function parsedIshikawaLabels(source) {
  mermaid.initialize({startOnLoad:false,securityLevel:'strict',flowchart:{htmlLabels:false}});
  const diagram = await mermaid.mermaidAPI.getDiagramFromText(source);
  assert.equal(diagram.type, 'ishikawa');
  // These are the actual encode/decode helpers shipped in the pinned 12.4 package.
  // Parser and text roundtrips establish no browser geometry.
  const {decodeEntities} = await import('mermaid/dist/chunks/mermaid.core/chunk-OWCVCYLK.mjs');
  const result = [];
  function visit(node, depth) {
    const document = new dom.window.DOMParser().parseFromString('<text>' + decodeEntities(node.text) + '</text>', 'image/svg+xml');
    assert.equal(document.querySelector('parsererror'), null);
    result.push({label:document.documentElement.textContent,depth});
    for (const child of node.children) visit(child, depth + 1);
  }
  visit(diagram.db.getRoot(), 0);
  return result;
}

test('actual native Ishikawa parser preserves punctuation, encoded newlines and repeated factor identity', async () => {
  const labels = [
    'problem: Synthetic queue/route - (why?)',
    'category: A:::B / - -> [Ward X] "quote" & café',
    'factor: first line\nsecond line\tretained',
    'factor: workstyle:plan&review',
    'category: Style observations',
    'factor: first line\nsecond line\tretained',
  ];
  const depths = [0,1,2,3,1,2];
  const source = 'ishikawa-beta\n' + labels.map((label,index) =>
    ' '.repeat(2 * Math.max(1,depths[index])) + literal(label)).join('\n') + '\n';
  assert.equal(canonicalSourceKind(source), 'ishikawa');
  assert.deepEqual(await parsedIshikawaLabels(source), labels.map((label,index) => ({label,depth:depths[index]})));
});

test('required Python Ishikawa fixtures preserve analytical identity and complete native labels', async () => {
  const load = async name => JSON.parse(await readFile(new URL('../examples/canonical/' + name, import.meta.url), 'utf8'));
  const native = await load('ishikawa.json');
  const fallback = await load('ishikawa_flowchart.json');
  const complex = await load('ishikawa_flowchart_complex.json');
  for (const view of [native,fallback,complex]) {
    assert.deepEqual(await validateCanonicalView(view), view);
    assert.equal(view.method, 'ishikawa');
    assert.equal(view.profile, 'ishikawa-exploratory-1');
  }
  for (const key of ['method','profile','record_fingerprint','input_fingerprint','reading_json']) assert.equal(native[key], fallback[key], key);
  assert.deepEqual(native.reading, fallback.reading);
  assert.notEqual(native.mermaid, fallback.mermaid);
  assert.notEqual(native.view_fingerprint, fallback.view_fingerprint);
  assert.equal(canonicalSourceKind(native.mermaid), 'ishikawa');
  for (const view of [fallback,complex]) assert.equal(canonicalSourceKind(view.mermaid), 'flowchart');
  assert.deepEqual(await parsedIshikawaLabels(native.mermaid),
    native.reading.bindings.map(row => ({label:row.display_label,depth:row.depth})));
  assert.ok(native.limitations.some(text => text.includes('bounded candidate')));
  assert.ok(fallback.limitations.some(text => text.includes('flowchart fallback')));
});
