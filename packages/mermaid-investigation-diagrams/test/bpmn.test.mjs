import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { JSDOM } from 'jsdom';
import { bpmn, parseBpmn, validateBpmn, renderBpmn } from '../dist/bpmn/index.js';
import { parseBpmn as upstreamParse } from '../dist/bpmn/parser/bpmn.parser.js';
import { registerDiagrams } from '../dist/integration.js';
import { crossesBox } from '../dist/bpmn/routing.js';

const dom = new JSDOM('<!doctype html><html><body></body></html>');
globalThis.window = dom.window;
globalThis.document = dom.window.document;
globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
const { default: mermaid } = await import('mermaid');
await registerDiagrams(mermaid, [bpmn]);
const example = await readFile(new URL('../examples/bpmn.mmd', import.meta.url), 'utf8');
let serial = 0;
function svgFor(source, theme = 'default') {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.id = `bpmn-unit-${++serial}`;
  const model = parseBpmn(source);
  renderBpmn(svg, model, validateBpmn(model), theme);
  return svg;
}
function group(svg, id) {
  const element = svg.querySelector(`[data-node-id="${id}"]`);
  assert.ok(element, `Missing element ${id}`);
  return element;
}
function shapeCenter(svg, id) {
  const shape = group(svg, id).querySelector('rect, circle, polygon');
  assert.ok(shape);
  if (shape.tagName === 'circle') return { x: +shape.getAttribute('cx'), y: +shape.getAttribute('cy') };
  if (shape.tagName === 'rect') return { x: +shape.getAttribute('x') + +shape.getAttribute('width') / 2, y: +shape.getAttribute('y') + +shape.getAttribute('height') / 2 };
  const values = shape.getAttribute('points').split(/[ ,]+/u).map(Number);
  return { x: (Math.min(...values.filter((_, i) => i % 2 === 0)) + Math.max(...values.filter((_, i) => i % 2 === 0))) / 2, y: (Math.min(...values.filter((_, i) => i % 2 === 1)) + Math.max(...values.filter((_, i) => i % 2 === 1))) / 2 };
}

test('pinned MIT parser originals retain their upstream Git blob identities', async () => {
  const root = new URL('../src/bpmn/vendor/', import.meta.url);
  const manifest = JSON.parse(await readFile(new URL('source-manifest.json', root), 'utf8'));
  assert.equal(manifest.commit, '32b3737dc59262dd166ab258c7dc8a2c28e6df4a');
  for (const file of manifest.sources) {
    const bytes = await readFile(new URL(file.stored, root));
    const hash = createHash('sha1').update(`blob ${bytes.length}\0`).update(bytes).digest('hex');
    assert.equal(hash, file.git_blob, file.path);
  }
  assert.match(await readFile(new URL('LICENSE', root), 'utf8'), /Permission is hereby granted/u);
});

test('upstream declarations, nesting, metadata, chained arrows and underscore IDs survive adaptation', () => {
  const model = parseBpmn(example);
  assert.equal(model.kind, 'bpmn');
  assert.equal(model.title, 'Synthetic order coordination');
  assert.match(model.accessibilityTitle, /Two participants/u);
  assert.equal(model.nodes.find(node => node.id === 'overdue').attributes.parent, 'review');
  assert.equal(model.nodes.find(node => node.id === 'review').attributes.qualifier, 'user');
  assert.equal(model.edges.filter(edge => edge.attributes.kind === 'message').length, 2);
  assert.ok(model.edges.some(edge => edge.from === 'accepted' && edge.to === 'prepare' && edge.label === 'yes'));
  const underscored = parseBpmn('bpmn-beta\nstart _start "Start"\ntask bpmn_flow_1 "Task"\n_start --> bpmn_flow_1');
  assert.equal(underscored.nodes[0].id, '_start');
  assert.equal(underscored.edges[0].id, 'bpmn_flow_2');
  const generated = parseBpmn('bpmn-beta\nstart "Without id"\ntask task-1 "Named"\nend');
  assert.equal(new Set(generated.nodes.map(node => node.id)).size, 3);
  assert.ok(generated.nodes.every(node => node.id && node.label));
  assert.deepEqual(validateBpmn(model), {});
});

test('lexical, syntactic, reference, duplicate and placement errors remain located', () => {
  for (const [source, pattern] of [
    ['bpmn-beta\nstart s\ns --> absent', /not declared.*Declare/u],
    ['bpmn-beta\ntask a\ntask a', /already declared/u],
    ['bpmn-beta\nstart a\n  task b', /cannot be indented/u],
    ['bpmn-beta\nboundary timer timer1', /must be indented under/u],
    ['bpmn-beta\nend timer e', /cannot carry the timer trigger/u],
    ['bpmn-beta\nintermediate i', /must name what triggers/u],
    ['bpmn-beta\ntask a "unfinished', /Error lexing.*line 2/u],
    ['bpmn-beta\ntask a\na -->', /Error parsing.*line 3/u],
  ]) assert.throws(() => parseBpmn(source), pattern);
  assert.throws(() => upstreamParse('bpmn-beta\nend timer e', 5), /line 7/u);
  assert.throws(() => upstreamParse('bpmn-beta\ntask a\na -->', 5), /line 8/u);
});

test('unimplemented grammar features are rejected instead of drawn as another element', () => {
  for (const declaration of [
    'subprocess sub "Subprocess"', 'call action "Call"', 'group grp "Group"',
    'data info "Data"', 'data-input info "Input"', 'data-output info "Output"',
    'data-collection info "Collection"', 'data-store store1 "Store"', 'note note1 "Annotation"',
    'end error failure "Failure"', 'start conditional condition1 "Condition"',
    'end terminate terminate1 "Terminate"',
  ]) assert.throws(() => parseBpmn(`bpmn-beta\n${declaration}`), /Unsupported BPMN feature/u, declaration);
  for (const connector of ['..>', '...']) {
    assert.throws(() => parseBpmn(`bpmn-beta\ntask a\ntask b\na ${connector} b`), /Unsupported BPMN feature: association flow/u);
  }
});

test('flow and containment validation preserves participant boundaries', () => {
  const collaboration = 'bpmn-beta\npool p\n  task a\npool q\n  task b\n';
  assert.throws(() => parseBpmn(`${collaboration}a --> b`), /cannot cross pools/u);
  assert.doesNotThrow(() => parseBpmn(`${collaboration}a -.-> b`));
  assert.doesNotThrow(() => parseBpmn('bpmn-beta\npool p "Black box"\npool q\n  task b\np -.-> b'));
  assert.throws(() => parseBpmn('bpmn-beta\npool p\n  task a\n  task b\na -.-> b'), /different pools/u);
  assert.throws(() => parseBpmn('bpmn-beta\ntask a\ntask b\na -.-> b'), /different pools/u);
  assert.throws(() => parseBpmn(`${collaboration}p --> b`), /not pools/u);
  assert.throws(() => parseBpmn('bpmn-beta\npool p\n  xor choice\npool q\n  task b\nchoice -.-> b'), /cannot connect gateways/u);
  assert.throws(() => parseBpmn('bpmn-beta\npool p\n  lane l\n    task a\nl --> a'), /lanes cannot/u);
  assert.throws(() => parseBpmn('bpmn-beta\npool p\n  lane l\n    lane nested'), /directly inside a pool/u);
  assert.throws(() => parseBpmn('bpmn-beta\nlane orphan'), /directly inside a pool/u);
  assert.throws(() => parseBpmn('bpmn-beta\npool p\n  pool nested'), /top-level/u);
  assert.throws(() => parseBpmn('bpmn-beta\npool p\ntask orphan'), /must belong to a pool/u);
  assert.throws(() => parseBpmn('bpmn-beta\nstart s\ntask t\nt --> s'), /incoming sequence/u);
  assert.throws(() => parseBpmn('bpmn-beta\nend e\ntask t\ne --> t'), /outgoing sequence/u);
  assert.throws(() => parseBpmn('bpmn-beta\ntask t\n  boundary timer b\nt --> b'), /incoming sequence/u);
});

test('message event endpoints retain OMG catch/throw and cardinality constraints', () => {
  const connect = (from, to, connector = 's -.-> t') => `bpmn-beta\npool p\n  ${from}\npool q\n  ${to}\n${connector}`;
  for (const sender of ['start timer s', 'start message s', 'intermediate message s', 'throw signal s', 'end s']) {
    assert.throws(() => parseBpmn(connect(sender, 'task t')), /originate only from message throw\/end/u);
  }
  for (const receiver of ['end message t', 'throw message t', 'start timer t', 'intermediate signal t', 'start t']) {
    assert.throws(() => parseBpmn(connect('task s', receiver)), /target only message start\/catch\/boundary/u);
  }
  for (const sender of ['throw message s', 'end message s', 'user task s']) {
    for (const receiver of ['start message t', 'intermediate message t', 'user task t']) {
      assert.doesNotThrow(() => parseBpmn(connect(sender, receiver)));
    }
  }
  assert.doesNotThrow(() => parseBpmn('bpmn-beta\npool p\n  task send1\npool q\n  task activity\n    boundary message catch1\nsend1 -.-> catch1'));
  assert.throws(() => parseBpmn('bpmn-beta\npool p\n  task activity\n    boundary message catch1\npool q\n  task other\ncatch1 -.-> other'), /originate only/u);
  assert.throws(() => parseBpmn(connect('throw message s', 'task t', 's -.-> t\ns -.-> t')), /only one message-flow/u);
  assert.throws(() => parseBpmn(connect('task s', 'intermediate message t', 's -.-> t\ns -.-> t')), /only one message-flow/u);
});

test('resource bounds apply before lexing and to elements, flows and labels', () => {
  assert.throws(() => parseBpmn(`bpmn-beta\n%%${'界'.repeat(90000)}`), /source exceeds/u);
  assert.throws(() => parseBpmn(`bpmn-beta\n${Array.from({ length: 129 }, (_, i) => `task n${i}`).join('\n')}`), /limited to 128/u);
  assert.throws(() => parseBpmn(`bpmn-beta\ntask a\ntask b\n${'a --> b\n'.repeat(257)}`), /256 flows/u);
  assert.throws(() => parseBpmn(`bpmn-beta\ntask a "${'x'.repeat(2001)}"`), /at most 2000/u);
  assert.throws(() => parseBpmn(`bpmn-beta\ntitle ${'x'.repeat(2001)}\ntask a`), /metadata must be text/u);
  assert.throws(() => parseBpmn(`bpmn-beta\ntask a\ntask b\na -- ${'x'.repeat(2001)} --> b`), /flow label exceeds/u);
  assert.throws(() => parseBpmn('bpmn-beta'), /at least one element/u);
  for (const invalid of ['\0', '\u0001', '\ud800', '\udfff', '\ufffe']) {
    assert.throws(() => parseBpmn(`bpmn-beta\ntask a "${invalid}"`), /invalid Unicode/u);
    const forged = parseBpmn('bpmn-beta\ntask a');
    forged.nodes[0].label = invalid;
    assert.throws(() => validateBpmn(forged), /Unicode/u);
    forged.nodes[0].label = 'Restored'; forged.title = invalid;
    assert.throws(() => validateBpmn(forged), /Unicode/u);
  }
});

test('forged models cannot bypass containment, node or connector validation', () => {
  const fresh = () => parseBpmn('bpmn-beta\ntask a\ntask b\na --> b');
  for (const mutate of [
    model => { model.kind = 'bowtie'; },
    model => { model.nodes[0].id = '9bad'; },
    model => { model.nodes[0].attributes.parent = 'missing'; },
    model => { model.nodes[1].id = 'a'; },
    model => { model.nodes[0].attributes.url = 'https://example.test'; },
    model => { model.nodes[0].attributes.qualifier = 'imaginary'; },
    model => { model.options.direction = 'sideways'; },
    model => { model.options.direction = 7; },
    model => { model.title = ['not', 'text']; },
    model => { model.description = null; },
    model => { model.accessibilityTitle = 7; },
    model => { model.options.click = 'run'; },
    model => { model.loops.push({ id: 'l', edges: [] }); },
    model => { model.edges[0].from = 'missing'; },
    model => { model.edges[0].id = 'a'; },
    model => { model.edges[0].attributes.url = 'https://example.test'; },
    model => { model.edges[0].attributes.kind = 'association'; },
  ]) { const model = fresh(); mutate(model); assert.throws(() => validateBpmn(model)); }
});

test('SVG has nested participant frames, attached boundary events and distinct connector symbols', () => {
  const svg = svgFor(example);
  const review = group(svg, 'review').querySelector('rect');
  const overdue = group(svg, 'overdue').querySelector('circle');
  assert.equal(+overdue.getAttribute('cy'), +review.getAttribute('y') + +review.getAttribute('height'));
  assert.equal(group(svg, 'overdue').querySelectorAll('[data-bpmn-event-ring]').length, 2);
  assert.equal(group(svg, 'confirmed').querySelector('circle').getAttribute('stroke-width'), '4');
  assert.ok(group(svg, 'accepted').querySelector('polygon'));
  for (const node of parseBpmn(example).nodes.filter(node => node.type !== 'pool' && node.type !== 'lane')) {
    const parentPool = ['prepared', 'submit', 'reply', 'complete'].includes(node.id) ? 'customer' : 'supplier';
    const pool = group(svg, parentPool).querySelector('rect');
    const p = shapeCenter(svg, node.id);
    assert.ok(p.x >= +pool.getAttribute('x') && p.x <= +pool.getAttribute('x') + +pool.getAttribute('width'), `${node.id} pool x`);
    assert.ok(p.y >= +pool.getAttribute('y') && p.y <= +pool.getAttribute('y') + +pool.getAttribute('height'), `${node.id} pool y`);
  }
  const message = svg.querySelector('[data-bpmn-flow="message"] path');
  assert.equal(message.getAttribute('stroke-dasharray'), '7 5');
  assert.match(message.getAttribute('marker-start'), /message_start/u);
  assert.match(message.getAttribute('marker-end'), /message_end/u);
  const sequence = svg.querySelector('[data-bpmn-flow="sequence"] path');
  assert.equal(sequence.hasAttribute('stroke-dasharray'), false);
  assert.doesNotMatch(sequence.getAttribute('marker-end'), /message/u);
  assert.equal(svg.querySelector('[data-diagram-kind]').getAttribute('data-diagram-kind'), 'bpmn');
  assert.ok(svg.querySelector('desc').textContent.includes('Synthetic order coordination'));
});

test('direction changes geometry, including reverse and vertical pool layouts', () => {
  for (const direction of ['LR', 'RL', 'TB', 'TD', 'BT']) {
    const svg = svgFor(`bpmn-beta ${direction}\nstart s\ntask t\nend e\ns --> t --> e`);
    const a = shapeCenter(svg, 's'); const b = shapeCenter(svg, 'e');
    if (direction === 'LR') assert.ok(a.x < b.x);
    else if (direction === 'RL') assert.ok(a.x > b.x);
    else if (direction === 'BT') assert.ok(a.y > b.y);
    else assert.ok(a.y < b.y);
    const [x, y, width, height] = svg.getAttribute('viewBox').split(' ').map(Number);
    assert.ok([x, y, width, height].every(Number.isFinite) && width > 0 && height > 0);
    const collaboration = svgFor(example.replace('bpmn-beta LR', `bpmn-beta ${direction}`));
    const first = shapeCenter(collaboration, 'customer'); const second = shapeCenter(collaboration, 'supplier');
    assert.ok(['LR', 'RL'].includes(direction) ? first.y < second.y : first.x < second.x);
  }
});

test('connector routes avoid node captions and keep message paths distinct from sequence paths', () => {
  const svg = svgFor(example);
  const segments = path => {
    const points = Array.from(path.getAttribute('d').matchAll(/[ML]\s+([-\d.eE]+)\s+([-\d.eE]+)/gu), match => ({ x: Number(match[1]), y: Number(match[2]) }));
    return points.slice(1).map((end, index) => ({ start: points[index], end }));
  };
  const labels = Array.from(svg.querySelectorAll('[data-node-type="event"] text, [data-node-type="gateway"] text')).map(text => ({
    x: +text.getAttribute('data-layout-left'), y: +text.getAttribute('data-layout-top'),
    width: +text.getAttribute('data-layout-width'), height: +text.getAttribute('data-layout-height'),
  }));
  for (const path of svg.querySelectorAll('[data-bpmn-flow] > path')) for (const { start, end } of segments(path)) {
    assert.ok(labels.every(box => !crossesBox(start, end, box)), `Flow crossed a node caption: ${path.getAttribute('d')}`);
  }
  const sequences = Array.from(svg.querySelectorAll('[data-bpmn-flow="sequence"] > path')).flatMap(segments);
  for (const path of svg.querySelectorAll('[data-bpmn-flow="message"] > path')) for (const a of segments(path)) for (const b of sequences) {
    if (a.start.x === a.end.x && b.start.x === b.end.x && a.start.x === b.start.x) {
      const overlap = Math.min(Math.max(a.start.y, a.end.y), Math.max(b.start.y, b.end.y)) - Math.max(Math.min(a.start.y, a.end.y), Math.min(b.start.y, b.end.y));
      assert.ok(overlap <= 0, 'Message flow overlapped a sequence flow vertically');
    }
    if (a.start.y === a.end.y && b.start.y === b.end.y && a.start.y === b.start.y) {
      const overlap = Math.min(Math.max(a.start.x, a.end.x), Math.max(b.start.x, b.end.x)) - Math.max(Math.min(a.start.x, a.end.x), Math.min(b.start.x, b.end.x));
      assert.ok(overlap <= 0, 'Message flow overlapped a sequence flow horizontally');
    }
  }
});

test('all supported gateways, task types, event rings and triggers have SVG output', () => {
  const lines = ['bpmn-beta', 'accDescr { Multiline\n accessible description }'];
  for (const [i, type] of ['xor', 'and', 'or', 'event-gateway', 'complex'].entries()) lines.push(`${type} g${i} "${type}"`);
  for (const [i, type] of ['user', 'service', 'receive', 'send', 'manual', 'script', 'rule'].entries()) lines.push(`${type} task t${i} "${type}"`);
  for (const [i, declaration] of ['start', 'start message', 'start timer', 'start signal', 'intermediate timer', 'intermediate message', 'intermediate signal', 'throw', 'throw message', 'throw signal', 'end', 'end message', 'end signal'].entries()) lines.push(`${declaration} e${i} "${declaration}"`);
  const svg = svgFor(lines.join('\n'), 'dark');
  for (let i = 0; i < 5; i++) assert.ok(group(svg, `g${i}`).querySelector('polygon'));
  for (let i = 0; i < 7; i++) assert.equal(group(svg, `t${i}`).getAttribute('data-bpmn-task-type'), ['user', 'service', 'receive', 'send', 'manual', 'script', 'rule'][i]);
  for (let i = 0; i < 13; i++) assert.ok(group(svg, `e${i}`).querySelector('circle'));
  assert.equal(svg.querySelector('[data-background]').getAttribute('fill'), '#0b1120');
});

test('cycles, parallel branches, black-box pools, long labels and literal markup render safely', () => {
  const cycle = svgFor('bpmn-beta\ntask a "First"\ntask b "Second"\na --> b --> a\na -- repeat --> a');
  assert.equal(cycle.querySelectorAll('[data-bpmn-flow="sequence"]').length, 3);
  const branch = svgFor('bpmn-beta\nstart s\nand split\ntask a\ntask b\nand join\nend e\ns --> split\nsplit --> a --> join\nsplit --> b --> join\njoin --> e');
  assert.notEqual(shapeCenter(branch, 'a').y, shapeCenter(branch, 'b').y);
  const blackBox = svgFor('bpmn-beta\npool p "Black box"\npool q\n  task t\np -.-> t');
  assert.ok(group(blackBox, 'p').querySelector('rect'));
  const long = svgFor(`bpmn-beta\ntask a "${'<script>alert(1)</script> & 界 '.repeat(40)}"`);
  assert.equal(long.querySelectorAll('script, foreignObject, a, image').length, 0);
  assert.match(long.outerHTML, /&lt;script&gt;/u);
  assert.doesNotMatch(long.outerHTML, /\bNaN\b|\bInfinity\b/u);
  assert.ok(long.textContent.includes('<script>alert(1)</script>'));
});

test('actual Mermaid 12.4 parses and renders this external type in strict and dark modes', async () => {
  assert.equal(bpmn.detector('bpmn-beta LR\n'), true);
  assert.equal(bpmn.detector('bpmn-betax\n'), false);
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict' });
  assert.equal((await mermaid.parse(example)).diagramType, 'rcagent-bpmn');
  const light = await mermaid.render('bpmn-mermaid-light', example);
  assert.match(light.svg, /data-diagram-kind="bpmn"/u);
  assert.match(light.svg, /data-bpmn-flow="message"/u);
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', theme: 'dark' });
  const dark = await mermaid.render('bpmn-mermaid-dark', 'bpmn-beta\ntask safe "<script>example()</script>"');
  assert.match(dark.svg, /#0b1120/u);
  assert.match(dark.svg, /&lt;script&gt;/u);
  assert.doesNotMatch(dark.svg, /<script\b/iu);
  await assert.rejects(() => mermaid.parse('bpmn-beta\nsubprocess sub'), /Unsupported BPMN feature/u);
  const recovered = await mermaid.render('bpmn-after-error', 'bpmn-beta\nend safe "Recovered"');
  assert.match(recovered.svg, /Recovered/u);
  assert.doesNotMatch(recovered.svg, /Synthetic order coordination/u);
});
