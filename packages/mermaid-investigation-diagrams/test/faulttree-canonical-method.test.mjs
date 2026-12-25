import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { parseDiagram, validateCanonicalView, validateCanonicalMethodView, validateFaulttree } from '../dist/index.js';

const source = [
  'faulttree-beta',
  'node t top "Supplied top-event hypothesis" canonicalId="s-top"',
  'node g and "Supplied AND hypothesis" canonicalId="s-gate"',
  'node a basic "Supplied event A" canonicalId="s-a"',
  'node b undeveloped "Unresolved event B" canonicalId="s-b"',
  'edge d t -> g "Supplied decomposition" canonicalId="s-d" status="asserted"',
  'edge ea g -> a "First supplied input" canonicalId="s-ea" status="contested"',
  'edge eb g -> b "Second supplied input" canonicalId="s-eb" status="asserted"',
].join('\n');
const hash = text => 'sha256:' + createHash('sha256').update(text).digest('hex');
function bind(mermaid = source, change = () => {}, fields = {}) {
  const model = mermaid.startsWith('flowchart') ? null : parseDiagram(mermaid);
  const reading = {
    render_model: model,
    bindings: model?.nodes.map(n => ({ id: n.id, kind: n.type, display_label: n.label,
      attributes: n.attributes, canonical_id: n.attributes.canonicalId })) ?? [],
    relationships: model?.edges.map(e => ({ id: e.id, from_id: e.from, to_id: e.to,
      meaning: e.label, attributes: e.attributes, kind: 'decomposition',
      status: e.attributes.status, statement_id: e.attributes.canonicalId })) ?? [],
  };
  // Independent source/reading copies are needed to distinguish drift.
  const copied = JSON.parse(JSON.stringify(reading));
  change(copied);
  const value = { schema_version: 'investigation-view-1', method: 'faulttree',
    profile: 'nasa-faulttree-structure-1', data_class: 'generated_synthetic',
    record_fingerprint: hash('synthetic record for consumer composition'),
    input_fingerprint: hash('supplied structural worksheet'),
    mermaid, reading: copied, reading_json: JSON.stringify(copied),
    limitations: ['Portable consumer fixture; canonical record replay is a separate producer guarantee.'],
    ...fields };
  const envelope = Object.fromEntries(Object.keys(value).sort().filter(k => !['reading', 'view_fingerprint'].includes(k)).map(k => [k, value[k]]));
  value.view_fingerprint = hash(JSON.stringify(envelope));
  return value;
}

test('FTA canonical consumer retains literal structure without calculating event risk', async () => {
  assert.equal(typeof globalThis.document, 'undefined');
  const value = bind(), before = JSON.stringify(value);
  const result = await validateCanonicalMethodView(value);
  assert.equal(result.sourceKind, 'extension');
  assert.deepEqual(result.analysis, {});
  assert.deepEqual(result.model, {
    kind: 'faulttree', title: '', description: '', options: {},
    nodes: [
      { id: 't', type: 'top', label: 'Supplied top-event hypothesis', attributes: { canonicalId: 's-top' } },
      { id: 'g', type: 'and', label: 'Supplied AND hypothesis', attributes: { canonicalId: 's-gate' } },
      { id: 'a', type: 'basic', label: 'Supplied event A', attributes: { canonicalId: 's-a' } },
      { id: 'b', type: 'undeveloped', label: 'Unresolved event B', attributes: { canonicalId: 's-b' } },
    ],
    edges: [
      { id: 'd', from: 't', to: 'g', label: 'Supplied decomposition', attributes: { canonicalId: 's-d', status: 'asserted' } },
      { id: 'ea', from: 'g', to: 'a', label: 'First supplied input', attributes: { canonicalId: 's-ea', status: 'contested' } },
      { id: 'eb', from: 'g', to: 'b', label: 'Second supplied input', attributes: { canonicalId: 's-eb', status: 'asserted' } },
    ], loops: [], series: null, baseline: null,
  });
  assert.equal(JSON.stringify(value), before);
  assert.equal(result.analysis.canonicalRecordVerified, undefined);
  assert.equal(result.analysis.complete, undefined);
  assert.equal(result.analysis.probability, undefined);
});

for (const [name, mermaid, fields] of [
  ['different method', source, { method: 'other-method' }],
  ['different profile', source, { profile: 'other-profile' }],
  ['native source', 'flowchart TB\nn0["Supplied inventory"]', {}],
  ['protected profile on another route', 'flowchart TB\nn0["Supplied inventory"]', { method: 'other-method' }],
  ['different extension', 'seips-beta\nnode p person "Person"', {}],
]) test('FTA consumer requires method/profile/source agreement: ' + name, async () => {
  const value = bind(mermaid, () => {}, fields);
  await validateCanonicalView(value);
  await assert.rejects(() => validateCanonicalMethodView(value), /method, profile and source kind/);
});

for (const [name, change, pattern] of [
  ['model label', r => { r.render_model.nodes[0].label = 'Different hypothesis'; }, /parsed source and reading model/],
  ['model node order', r => { r.render_model.nodes.reverse(); }, /parsed source and reading model/],
  ['model edge endpoint', r => { r.render_model.edges[0].to = 'a'; }, /parsed source and reading model/],
  ['binding label', r => { r.bindings[0].display_label = 'Different claim'; }, /rendered bindings/],
  ['binding identity', r => { r.bindings[0].canonical_id = 'other'; }, /binding identity/],
  ['relationship endpoint', r => { r.relationships[0].to_id = 'b'; }, /rendered bindings or relationships/],
  ['relationship order', r => { r.relationships.reverse(); }, /rendered bindings or relationships/],
  ['relationship label', r => { r.relationships[0].meaning = 'Demonstrated causation'; }, /rendered bindings or relationships/],
  ['implicit relationship kind', r => { r.relationships[0].kind = 'control'; }, /relationship attributes/],
  ['relationship evidence identity', r => { r.relationships[0].statement_id = 'different'; }, /relationship attributes/],
  ['relationship status', r => { r.relationships[1].status = 'confirmed'; }, /relationship attributes/],
]) test('FTA consumer rejects a consistently rebound but drifting reading: ' + name, async () => {
  const value = bind(source, change);
  await validateCanonicalView(value);
  await assert.rejects(() => validateCanonicalMethodView(value), pattern);
});

for (const at of ['node', 'edge']) for (const probability of ['0', 'null', '0.25']) {
  test('FTA canonical structure profile excludes ' + at + ' probability ' + probability, async () => {
    const changed = at === 'node'
      ? source.replace('canonicalId="s-a"', 'canonicalId="s-a" probability=' + probability)
      : source.replace('canonicalId="s-d"', 'canonicalId="s-d" probability=' + probability);
    const value = bind(changed);
    await validateCanonicalView(value);
    if (probability === 'null') assert.deepEqual(validateFaulttree(parseDiagram(changed)), {});
    await assert.rejects(() => validateCanonicalMethodView(value), /structure profile excludes probability declarations/);
  });
}

for (const [name, changed, pattern] of [
  ['unsupported node type', source.replace('node a basic', 'node a summary'), /unsupported.*node type/],
  ['event-to-event decomposition', source.replace('edge d t -> g', 'edge d t -> a'), /decomposition gate/],
  ['repeated input identity', source.replace('edge eb g -> b', 'edge eb g -> a'), /distinct event inputs/],
  ['unreachable event', source + '\nnode extra basic "Unconnected supplied event"', /reachable/],
  ['unrelated option', source + '\noption mode=proof', /unsupported attribute mode/],
]) test('FTA canonical consumer composes public structural validation: ' + name, async () => {
  const value = bind(changed);
  await validateCanonicalView(value);
  await assert.rejects(() => validateCanonicalMethodView(value), pattern);
});

test('FTA does not merge distinct declared events merely because labels match', async () => {
  const sameLabels = source.replace('Unresolved event B', 'Supplied event A');
  const result = await validateCanonicalMethodView(bind(sameLabels));
  assert.deepEqual(result.model.nodes.filter(n => n.label === 'Supplied event A').map(n => n.id), ['a', 'b']);
  assert.deepEqual(result.analysis, {});
});
