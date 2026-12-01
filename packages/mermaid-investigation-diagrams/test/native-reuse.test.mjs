import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { JSDOM } from 'jsdom';
import { registerInvestigationDiagrams } from '../dist/index.js';

const dom=new JSDOM('<html><body></body></html>');
globalThis.window=dom.window;globalThis.document=dom.window.document;globalThis.CSSStyleSheet=dom.window.CSSStyleSheet;
const {default:mermaid}=await import('mermaid');
const fixtures=[
 ['flowchart-v2','flowchart TD\n A["Synthetic input"] --> B["Review"]'],
 ['mindmap','mindmap\n root((Synthetic))\n  Candidate'],
 ['timeline','timeline\n title Synthetic\n 2026 : Review'],
 ['gantt','gantt\n title Synthetic\n dateFormat YYYY-MM-DD\n section Review\n Task :a, 2026-01-01, 1d'],
 ['sequence','sequenceDiagram\n participant A\n participant B\n A->>B: Synthetic handoff'],
 ['stateDiagram','stateDiagram-v2\n [*] --> Proposed\n Proposed --> [*]'],
 ['block','block-beta\n columns 2\n a["A"] b["B"]\n a --> b'],
 ['journey','journey\n title Synthetic\n section Review\n Task: 3: A'],
 ['sankey','sankey-beta\n\nSource,Target,1'],
 ['quadrantChart','quadrantChart\n title Synthetic\n x-axis Low --> High\n y-axis Low --> High\n quadrant-1 Review\n Item: [0.4, 0.6]'],
 ['xychart','xychart-beta\n title "Synthetic"\n x-axis [A, B]\n y-axis "Value" 0 --> 10\n line [2, 5]'],
 ['requirement','requirementDiagram\n requirement review {\n id: 1\n text: Review\n risk: low\n verifymethod: test\n }'],
 ['kanban','kanban\n proposed[Proposed]\n  task[Review]'],
];
for(const kind of ['ishikawa','eventmodeling','swimlane','cynefin']){
 fixtures.push([kind,await readFile(new URL('../examples/native/'+kind+'.mmd',import.meta.url),'utf8')]);
}
test('all seventeen reused native parsers remain available before and after extension registration',async(t)=>{
 for(const phase of ['native-only','extensions-registered']){
  if(phase==='extensions-registered') await registerInvestigationDiagrams(mermaid);
  mermaid.initialize({startOnLoad:false,securityLevel:'strict',cynefin:{seed:42}});
  for(const [type,source] of fixtures) await t.test(phase+': '+type,async()=>{
   assert.equal((await mermaid.parse(source)).diagramType,type);
  });
 }
});
