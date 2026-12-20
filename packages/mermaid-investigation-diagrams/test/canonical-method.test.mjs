import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { parseDiagram, validateCanonicalView, validateCanonicalMethodView } from '../dist/index.js';

const hash = value => 'sha256:' + createHash('sha256').update(value).digest('hex');
const partial = mode => 'stamp-beta\noption mode=' + mode + '\nnode c controller "Declared controller"\nnode p process "Declared process"';
for (const [name, change] of [
  ['missing bindings', reading => { delete reading.bindings; }],
  ['missing relationships', reading => { delete reading.relationships; }],
  ['binding label', reading => { reading.bindings[0].display_label = 'Different reading label'; }],
  ['binding type', reading => { reading.bindings[0].kind = 'process'; }],
  ['binding attributes', reading => { reading.bindings[0].attributes = { source: 'another source' }; }],
  ['binding canonical identity', reading => { reading.bindings[0].canonical_id = 'another identity'; }],
  ['relationship endpoint', reading => { reading.relationships[0].to_id = 'c'; }],
  ['relationship meaning', reading => { reading.relationships[0].meaning = 'Another relationship'; }],
  ['relationship kind', reading => { reading.relationships[0].kind = 'feedback'; }],
  ['relationship status', reading => { reading.relationships[0].status = 'absent'; }],
  ['relationship statement', reading => { reading.relationships[0].statement_id = 'another statement'; }],
]) test('consumer rejects public reading projection drift: ' + name, async () => {
  const source = partial('STAMP') + '\nedge e c -> p "Supplied command" kind=control';
  const original = bind(source);
  const reading = structuredClone(original.reading); change(reading);
  const value = bind(source, 'STAMP', { reading, reading_json: JSON.stringify(reading) });
  assert.deepEqual(await validateCanonicalView(value), value);
  await assert.rejects(() => validateCanonicalMethodView(value), /rendered binding|rendered relationship/);
});
for (const [name, change] of [
  ['missing manifest', reading => { delete reading.render_model; }],
  ['different label', reading => { reading.render_model.nodes[0].label = 'Different supplied label'; }],
  ['different endpoint', reading => { reading.render_model.nodes[1].id = 'other'; }],
  ['invented analysis edge', reading => { reading.render_model.edges.push({ id: 'e', from: 'c', to: 'p', label: 'Invented control', attributes: { kind: 'control' } }); }],
]) test('consumer rejects reading/source drift: ' + name, async () => {
  const original = bind(partial('STAMP'));
  const reading = structuredClone(original.reading); change(reading);
  const value = bind(partial('STAMP'), 'STAMP', { reading, reading_json: JSON.stringify(reading) });
  assert.deepEqual(await validateCanonicalView(value), value);
  await assert.rejects(() => validateCanonicalMethodView(value), /parsed source and reading model differ/);
});
function bind(source, mode = 'STAMP', changes = {}) {
  const model = source.startsWith('flowchart') ? null : parseDiagram(source);
  const reading = JSON.parse(JSON.stringify({ mode, completeness: 'partial supplied inventory',
    render_model: model,
    bindings: model?.nodes.map(node => ({ id: node.id, kind: node.type, display_label: node.label,
      attributes: node.attributes, canonical_id: node.attributes.canonicalId })) ?? [],
    relationships: model?.edges.map(edge => ({ id: edge.id, from_id: edge.from, to_id: edge.to,
      meaning: edge.label, attributes: edge.attributes, kind: edge.attributes.kind,
      status: edge.attributes.status, statement_id: edge.attributes.canonicalId })) ?? [],
  }));
  const value = {
    schema_version: 'investigation-view-1', method: 'stamp', profile: 'mit-control-worksheet-1',
    record_fingerprint: hash('synthetic record'), input_fingerprint: hash('synthetic worksheet'),
    data_class: 'generated_synthetic', mermaid: source, reading, reading_json: JSON.stringify(reading),
    limitations: ['Fixture for consumer composition; canonical input replay is a separate requirement.'], ...changes,
  };
  const envelope = Object.fromEntries(Object.keys(value).sort().filter(key => !['reading', 'view_fingerprint'].includes(key)).map(key => [key, value[key]]));
  value.view_fingerprint = hash(JSON.stringify(envelope));
  return value;
}

for (const mode of ['STAMP', 'CAST', 'STPA']) test('DOM-free consumer composes the existing validator for partial ' + mode, async () => {
  assert.equal(typeof globalThis.document, 'undefined');
  const original = bind(partial(mode), mode);
  const before = JSON.stringify(original);
  const admitted = await validateCanonicalMethodView(original);
  assert.deepEqual(admitted.view, original);
  assert.equal(admitted.sourceKind, 'extension');
  assert.equal(admitted.model.kind, 'stamp');
  assert.equal(admitted.model.options.mode, mode);
  assert.equal(admitted.model.nodes.length, 2);
  assert.equal(admitted.model.edges.length, 0);
  assert.deepEqual(admitted.model, {
    kind: 'stamp', title: '', description: '', options: { mode },
    nodes: [{ id: 'c', type: 'controller', label: 'Declared controller', attributes: {} },
      { id: 'p', type: 'process', label: 'Declared process', attributes: {} }],
    edges: [], loops: [], series: null, baseline: null,
  });
  assert.deepEqual(admitted.analysis, {});
  assert.equal(JSON.stringify(original), before);
});

for (const [name, source, mode, changes, pattern] of [
  ['wrong method', partial('STAMP'), 'STAMP', { method: 'causal-proof' }, /method, profile and source kind/],
  ['protected profile on a different route', 'flowchart TB\nn0["Partial inventory"]', 'STAMP', { method: 'other-method' }, /method, profile and source kind/],
  ['wrong profile', partial('STAMP'), 'STAMP', { profile: 'unregistered-profile' }, /method, profile and source kind/],
  ['native source with stamp identity', 'flowchart TB\nn0["Partial inventory"]', 'STAMP', {}, /method, profile and source kind/],
  ['different extension with stamp identity', 'seips-beta\nnode p person "Person"', 'STAMP', {}, /method, profile and source kind/],
  ['different mode in reading', partial('CAST'), 'STPA', {}, /reading and source mode/],
  ['missing mode', 'stamp-beta\nnode c controller "Controller"\nnode p process "Process"', undefined, {}, /reading and source mode/],
  ['reversed control', partial('STAMP') + '\nedge e p -> c "Supplied control" kind=control', 'STAMP', {}, /control edge/],
  ['unattached constraint', partial('CAST') + '\nnode k constraint "Supplied constraint"', 'CAST', {}, /constraint.*target/],
  ['self feedback', partial('STAMP') + '\nedge e c -> c "Self feedback" kind=feedback', 'STAMP', {}, /distinct nodes/],
  ['unowned contribution', partial('CAST') + '\nnode u unsafe_action "Supplied contribution"', 'CAST', {}, /one source controller/],
  ['STPA missing category', partial('STPA') + '\nnode u unsafe_action "Supplied action" context="Supplied context"', 'STPA', {}, /UCAcategory/],
  ['STPA missing context', partial('STPA') + '\nnode u unsafe_action "Supplied action" UCAcategory=duration', 'STPA', {}, /explicit context/],
]) test('method composition rejects ' + name + ' after a consistent envelope', async () => {
  const value = bind(source, mode, changes);
  assert.deepEqual(await validateCanonicalView(value), value);
  await assert.rejects(() => validateCanonicalMethodView(value), pattern);
});

test('an old native canonical route remains a checked envelope without a new specialist claim', async () => {
  const value = bind('flowchart TB\nn0["Supplied finding"]', 'STAMP',
    { method: 'action-traceability', profile: 'source-linked-1' });
  const result = await validateCanonicalMethodView(value);
  assert.equal(result.sourceKind, 'flowchart');
  assert.equal(result.model, null);
  assert.equal(result.analysis, null);
});

test('consumer structural admission does not claim canonical-record replay or truth', async () => {
  const value = bind(partial('CAST').replace('Declared controller', 'Another supplied controller'), 'CAST');
  const result = await validateCanonicalMethodView(value);
  assert.equal(result.model.nodes[0].label, 'Another supplied controller');
  assert.equal(result.analysis.canonicalRecordVerified, undefined);
  assert.equal(result.analysis.complete, undefined);
  // A caller with the original record still has to use Python verify_stamp_view.
});
