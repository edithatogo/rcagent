import test from 'node:test';
import assert from 'node:assert/strict';
import { parseDiagram, LIMITS } from '../dist/parser.js';
import { allowedAttributes, requireAcyclic, reachable, validateStructure } from '../dist/validate.js';

test('parses quoted Unicode, metadata, branches, comments and options without interpretation', () => {
  const model = parseDiagram(`%% a comment\r\nfaulttree-beta\r\n
title "Synthetic Ω review"
accDescr "A complete account"
node top top "Delayed\\nnotification" status=hypothesis evidence=["a", "b"]
node leaf basic "No reply" probability=null
edge link top -> leaf "possible" status=unknown
option example=true amount=1.25
`);
  assert.equal(model.title, 'Synthetic Ω review');
  assert.equal(model.description, 'A complete account');
  assert.deepEqual(model.nodes[0].attributes.evidence, ['a', 'b']);
  assert.equal(model.nodes[0].label, 'Delayed\nnotification');
  assert.equal(model.nodes[1].attributes.probability, null);
  assert.deepEqual(model.options, { example: true, amount: 1.25 });
});

test('parses distinct special syntax but leaves semantics for method validators', () => {
  const loop = parseDiagram('causalloop-beta\nnode a variable "A"\nedge e a -> a "self" sign=+\nloop l e');
  assert.equal(loop.edges[0].attributes.sign, '+');
  assert.deepEqual(loop.loops, [{ id: 'l', edges: ['e'] }]);
  const series = parseDiagram('xmrchart-beta\nseries "Time" 1 2 null 3\nbaseline 2');
  assert.deepEqual(series.series.values, [1, 2, null, 3]);
  assert.equal(series.baseline, 2);
  assert.equal(parseDiagram('fram-beta\naccTitle "Title"').accessibilityTitle, 'Title');
});

const invalid = [
  ['', /missing/], ['graph LR', /keyword/], ['fram-beta\nnode a function', /node requires/],
  ['fram-beta\nnode 1bad function "A"', /identifier/],
  ['fram-beta\nnode a function A', /quoted/], ['fram-beta\nnode a function ""', /nonempty/],
  ['fram-beta\nnode a function "A" input="unterminated', /unterminated/],
  ['fram-beta\nnode a function "A" input=[[]]', /nested/],
  ['fram-beta\nnode a function "A" input=]', /unmatched/],
  ['fram-beta\nnode a function "A" input=[1,', /unterminated/],
  ['fram-beta\nnode a function "A" input=NaN', /invalid JSON/],
  ['fram-beta\nnode a function "A" input=Infinity', /invalid JSON/],
  ['fram-beta\nnode a function "A" input=1e999', /finite scalars/],
  ['fram-beta\nnode a function "A" input=[{}]', /finite scalars/],
  ['fram-beta\nnode a function "A" input={}', /invalid unquoted/],
  ['fram-beta\nnode a function "A" input=x input=y', /duplicate/],
  ['fram-beta\nnode a function "A" constructor=x', /reserved/],
  ['fram-beta\nnode a function "A" __proto__=x', /key=value/],
  ['fram-beta\nnode a function "A" garbage', /key=value/],
  ['fram-beta\nedge e a --> b "wrong"', /edge requires/],
  ['causalloop-beta\nloop l', /loop requires/], ['xmrchart-beta\noption', /requires/],
  ['xmrchart-beta\nseries "A" 1', /series/], ['xmrchart-beta\nseries "A" 1 true', /numbers/],
  ['xmrchart-beta\nbaseline 1', /at least two/], ['xmrchart-beta\nbaseline 2 3', /malformed baseline/],
  ['xmrchart-beta\nbaseline 2\nbaseline 2', /duplicate/],
  ['xmrchart-beta\nseries "A" 1 2\nseries "B" 1 2', /one named/],
  ['fram-beta\ntitle "A"\ntitle "B"', /duplicate/],
  ['fram-beta\ntitle "A" "B"', /malformed/], ['fram-beta\nclick a href "javascript:alert(1)"', /unsupported/],
  ['fram-beta\n%%{init: {}}%%', /unsupported/],
  ['fram-beta\nnode a function "\\u0001"', /control character/],
  ['fram-beta\nnode a function "A" status="\\ud800"', /invalid Unicode/],
  ['fram-beta\nnode a function "\\udfff"', /invalid Unicode/],
  ['fram-beta\nnode a function "A" evidence=["\\uffff"]', /invalid Unicode/],
  ['fram-beta\nnode a function "A" status="\ud800"', /invalid Unicode/],
];
for (const [source, message] of invalid) test(`rejects ${JSON.stringify(source).slice(0,100)}`, () => {
  assert.throws(() => parseDiagram(source), message);
});

test('bounds source, labels, tokens and elements', () => {
  assert.throws(() => parseDiagram('x'.repeat(LIMITS.sourceBytes + 1)), /source exceeds/);
  assert.throws(() => parseDiagram('fram-beta', 'stamp'), /mismatched/);
  assert.throws(() => parseDiagram(`fram-beta\nnode a function "${'x'.repeat(LIMITS.label+1)}"`), /bounded/);
  assert.throws(() => parseDiagram(`fram-beta\nnode a function "A" input="${'x'.repeat(LIMITS.label*4)}"`), /size limit/);
  assert.throws(() => parseDiagram('fram-beta\n' + Array.from({length:129}, (_,i)=>`node n${i} function "A"`).join('\n')), /element limit/);
});

test('structure validates identity and retains rejected/contradictory metadata', () => {
  const model = parseDiagram('fram-beta\nnode a function "A" status=rejected counterevidence="e2"\nnode b function "B"\nedge e a -> b "coupling"');
  validateStructure(model, ['function'], [], []);
  assert.deepEqual([...reachable(model, 'a')], ['a','b']);
  assert.deepEqual([...reachable(model, 'b', true)], ['b','a']);
  requireAcyclic(model);
  model.edges.push({id:'f',from:'b',to:'a',label:'return',attributes:{}});
  assert.throws(() => requireAcyclic(model), /cycle/);
  const clone = structuredClone(model); clone.nodes.push(clone.nodes[0]);
  assert.throws(() => validateStructure(clone,['function'],[],[]), /duplicate/);
  model.edges[0].to = 'missing';
  assert.throws(() => validateStructure(model,['function'],[],[]), /unknown endpoint/);
});

test('rejects unsupported and malformed attributes without silent coercion', () => {
  for (const [attrs,allowed,message] of [
    [{bad:true}, [], /unsupported/], [{status:false}, ['status'], /metadata/],
    [{n:NaN}, ['n'], /invalid attribute/], [{n:[]}, [], /unsupported/],
    [{n:Array(4097).fill('a')}, ['n'], /too many/],
  ]) assert.throws(()=>allowedAttributes(attrs,allowed,'test'),message);
  const model = parseDiagram('fram-beta\nnode a unsupported "A"');
  assert.throws(()=>validateStructure(model,['function'],[],[]), /node type/);
  model.nodes[0].type='function'; model.loops=[{id:'l',edges:[]}];
  assert.throws(()=>validateStructure(model,['function'],[],[]), /loops/);
  model.loops=[]; model.baseline=2;
  assert.throws(()=>validateStructure(model,['function'],[],[]), /series and baseline/);
});
