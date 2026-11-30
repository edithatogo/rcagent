import test from 'node:test';
import assert from 'node:assert/strict';
import { JSDOM } from 'jsdom';
import { parseDomainstorytelling as parse, validateDomainstorytelling as validate, domainstorytelling } from '../dist/domainstorytelling.js';

const basic='domainstorytelling-beta\nA_Customer : 01 -- "places" -> W_Order';
function valid(source=basic){ const model=parse(source);validate(model);return model; }
test('proposed numbered-sentence grammar retains actor, activity and object with unspecified viewpoint',()=>{
 const model=valid(); assert.equal(model.options.mode,'unspecified');
 assert.deepEqual(model.nodes.map(n=>n.type),['actor','work_object','activity']);
 assert.equal(model.nodes.find(n=>n.type==='activity').attributes.step,1);
 assert.equal(model.nodes.find(n=>n.type==='work_object').attributes.canonicalId,'W_Order');
 assert.equal(model.edges.length,2);
});
test('declarations, forward/reverse chains, nested contexts and exact instance annotations',()=>{
 const model=valid(`domainstorytelling-beta
option mode=as_imagined
group G_Office "Office" {
group G_Team "Team" {
A_Customer "Customer" people
A_Clerk "Clerk" person
W_Order "Order" folder
A_Customer : 01 -- "places" -> W_Order -- "to" -> A_Clerk id S_Open
}
}
A_Clerk : 01 -- "reviews" -> W_Order <- "checks" -- A_Customer id S_Close in G_Office
annotate actor A_Clerk "Handles exceptions"
annotate group G_Team "Candidate context"
annotate sentence S_Open "First concurrent sentence"
annotate sentence S_Close "Second concurrent sentence"
annotate workobject W_Order@S_Close "Reviewed instance"`);
 assert.equal(model.nodes.filter(n=>n.type==='activity').length,4);
 assert.equal(model.nodes.filter(n=>n.type==='work_object').length,2);
 assert.equal(model.nodes.find(n=>n.id==='G_Team').attributes.parent,'G_Office');
 assert.deepEqual(model.nodes.find(n=>n.id==='A_Customer').attributes.groups,['G_Office','G_Team']);
 const objects=model.nodes.filter(n=>n.type==='work_object');
 assert.equal(objects[0].attributes.annotations,undefined);
 assert.deepEqual(objects[1].attributes.annotations,['Reviewed instance']);
 assert.ok(model.nodes.filter(n=>n.type==='activity').every(n=>n.attributes.annotations.length === 1));
 const before=structuredClone(model);validate(model);assert.deepEqual(model,before);
});
test('explicit sentence IDs disambiguate concurrent activities and unused actors remain declared',()=>{
 const m=valid(`domainstorytelling-beta
A_Observer "Observer" system
A_A : 02 -- "reads" -> W_X id S_One
A_A : 02 -- "writes" -> W_X id S_Two
annotate sentence S_Two "Only this sentence"`);
 assert.ok(m.nodes.some(n=>n.id==='A_Observer'));
 assert.equal(m.nodes.filter(n=>n.type==='activity'&&n.attributes.annotations).length,1);
});
for(const [name,source,pattern] of [
 ['invalid start','W_X : 1 -- "does" -> A_A',/start with an actor/],
 ['zero step','A_A : 0 -- "does" -> W_X',/step/],
 ['fractional step','A_A : 1.5 -- "does" -> W_X',/step/],
 ['bad arrow','A_A : 1 -- "does" <- W_X',/arrows/],
 ['missing label','A_A : 1 -- does -> W_X',/quoted/],
 ['missing chain target','A_A : 1 -- "does" ->',/chain/],
 ['invalid target','A_A : 1 -- "does" -> wrong',/work object/],
 ['initial actor target','A_A : 1 -- "does" -> A_B',/work object/],
 ['ambiguous numeric annotation','A_A : 1 -- "does" -> W_X\nA_A : 1 -- "checks" -> W_X\nannotate sentence 1 "Ambiguous"',/ambiguous/],
 ['unknown group','A_A : 1 -- "does" -> W_X in G_Missing',/group membership/],
 ['bad sentence ID','A_A : 1 -- "does" -> W_X id wrong',/sentence ID/],
 ['duplicate sentence ID','A_A : 1 -- "does" -> W_X id S_X\nA_A : 2 -- "does" -> W_X id S_X',/duplicate sentence/],
 ['duplicate suffix','A_A : 1 -- "does" -> W_X id S_X id S_Y',/duplicate sentence suffix/],
 ['unknown annotation','A_A : 1 -- "does" -> W_X\nannotate sentence S_No "Missing"',/annotation target/],
 ['unsupported icon','A_A "A" remoteicon\nA_A : 1 -- "does" -> W_X',/unsupported icon/],
 ['external icon pack','A_A "A" pack:remote\nA_A : 1 -- "does" -> W_X',/group membership/],
 ['duplicate declaration','A_A "A"\nA_A "B"\nA_A : 1 -- "does" -> W_X',/duplicate entity/],
 ['unexpected declaration suffix','A_A "A" person junk\nA_A : 1 -- "does" -> W_X',/group membership/],
 ['unclosed group','group G_X "X" {\nA_A : 1 -- "does" -> W_X',/unclosed/],
 ['unmatched group close','}',/unmatched/],
 ['unused object','W_Unused "Unused"\nA_A : 1 -- "does" -> W_X',/unused work/],
 ['unsupported statement','click A_A "https://example.com"',/expected actor/],
 ['invalid source Unicode','A_A : 1 -- "bad\ud800" -> W_X',/Unicode/],
 ['invalid escaped Unicode','A_A : 1 -- "bad\\ud800" -> W_X',/label/],
]) test(`story rejects ${name}`,()=>assert.throws(()=>valid(`domainstorytelling-beta\n${source}`),pattern));
test('semantic validation rejects malformed typed graph declarations',()=>{
 for(const change of [m=>m.nodes.find(n=>n.type==='activity').attributes.step=-1,
 m=>m.nodes.find(n=>n.type==='activity').attributes.mode='as_done',
 m=>m.edges[0].attributes.kind='causes',m=>m.edges.pop(),
 m=>m.nodes[0].attributes.annotations=1,m=>m.nodes[0].attributes.parent='G_X',
 m=>m.nodes[0].attributes.icon=['people'],m=>m.options.mode=['unspecified'],
 m=>m.nodes.push({id:'G_X',type:'group',label:'Cyclic',attributes:{parent:'G_X'}})]) {
 const m=valid();change(m);assert.throws(()=>validate(m));
 }
 const generic='domainstorytelling-beta\noption mode=unspecified\nnode A actor "A" icon=person\nnode X activity "reads" step=1 mode=unspecified\nnode W work_object "W" icon=document\nedge a A -> X "subject" kind=subject\nedge b X -> W "object" kind=object';
 assert.equal(valid(generic).nodes.length,3);
});
test('actual Mermaid renders built-in icons, group membership, annotations and safe text',async()=>{
 const dom=new JSDOM('<html><body></body></html>');globalThis.window=dom.window;globalThis.document=dom.window.document;globalThis.CSSStyleSheet=dom.window.CSSStyleSheet;
 const {default:mermaid}=await import('mermaid');await mermaid.registerExternalDiagrams([domainstorytelling]);mermaid.initialize({startOnLoad:false,securityLevel:'strict'});
 const icons=['document','folder','email','conversation','call','info'];
 const source=['domainstorytelling-beta','group G_X "Context"','A_A "A" system in G_X',...icons.map((icon,i)=>`W_${i} "Object ${i}" ${icon}`),...icons.map((_,i)=>`A_A : ${i+1} -- "<script>text only</script>" -> W_${i} in G_X`)].join('\n');
 const {svg}=await mermaid.render('story-real',source);const document=new dom.window.DOMParser().parseFromString(svg,'image/svg+xml');
 assert.equal(document.querySelector('parsererror,script,foreignObject,image,a'),null);
 for(const icon of [...icons,'system']) assert.ok(document.querySelector(`[data-symbol="${icon}"]`));
 assert.ok(document.querySelector('[data-node-type="group"]'));
 assert.match(document.documentElement.textContent,/Groups: Context/);
 assert.match(document.documentElement.textContent,/<script>text only<\/script>/);
});

test('actor continuations stay anchored to the latest work object in both directions',()=>{
 const m=valid('domainstorytelling-beta\nA_Sales : 01 -- "hands over" -> W_Lead -- "to" -> A_Consulting -- "and" -> A_Onboarding <- "reviews" -- A_Manager');
 const object=m.nodes.find(n=>n.type==='work_object');
 const actions=m.nodes.filter(n=>n.type==='activity');
 for(const action of actions.slice(1,3)) assert.equal(m.edges.find(e=>e.to===action.id).from,object.id);
 assert.equal(m.edges.find(e=>e.from===actions[3].id).to,object.id);
 assert.equal(m.edges.find(e=>e.to===actions[3].id).from,'A_Manager');
});
test('an unambiguous numeric sentence annotation resolves its exact sentence',()=>{
 const m=valid(basic+'\nannotate sentence 01 "One sentence"');
 assert.deepEqual(m.nodes.find(n=>n.type==='activity').attributes.annotations,['One sentence']);
});

test('reverse continuations accept actors only',()=>{
 assert.throws(()=>valid('domainstorytelling-beta\nA_A : 1 -- "creates" -> W_A <- "updates" -- W_B'),/reverse continuations require an actor/);
});
