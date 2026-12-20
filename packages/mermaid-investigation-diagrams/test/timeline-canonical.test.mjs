import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { JSDOM } from 'jsdom';
import { validateCanonicalView, canonicalSourceKind } from '../dist/canonical-view.js';

const dom = new JSDOM('<!doctype html><html><body></body></html>');
globalThis.window = dom.window;
globalThis.document = dom.window.document;
globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
const { default: mermaid } = await import('mermaid');
const { decodeEntities } = await import('mermaid/dist/chunks/mermaid.core/chunk-OWCVCYLK.mjs');
mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', flowchart: { htmlLabels: false } });
function literal(value) {
  const parsed = new dom.window.DOMParser().parseFromString('<text>' + decodeEntities(value) + '</text>', 'image/svg+xml');
  assert.equal(parsed.querySelector('parsererror'), null);
  return parsed.documentElement.textContent;
}
const load = async name => JSON.parse(await readFile(new URL('../examples/canonical/' + name, import.meta.url), 'utf8'));
const filenames = ['timeline_partial_order.json', 'timeline_uncertainty.json', 'timeline_inconsistent.json',
  'decision_time.json', 'decision_time_empty.json'];
const hiddenMarkers = ['Later test result confirms an adverse outcome.', 'late-time', 'late-record', 'late-a', 'early-b',
  'Internal note intentionally not included.'];
const edgeKey = edge => JSON.stringify([edge.before_event_id, edge.after_event_id, edge.kind, edge.support_ids]);

for (const filename of filenames) test(filename + ' preserves only admitted temporal assertions through actual native Mermaid', async () => {
  const view = await load(filename);
  const decision = filename.startsWith('decision_time');
  assert.equal(view.method, decision ? 'decision_time' : 'timeline');
  assert.equal(view.profile, decision ? 'd3-decision-time-1' : 'd2-partial-order-1');
  assert.equal(canonicalSourceKind(view.mermaid), 'flowchart');
  assert.deepEqual(await validateCanonicalView(view), view);
  const reading = view.reading;
  assert.equal(reading.scope.kind, decision ? 'decision_time' : 'retrospective');
  assert.equal(reading.clock_detail_scope, decision ? 'summary_only' : 'source_assertions');
  assert.equal(reading.fingerprint_scope, 'admitted_observation');
  assert.equal(reading.presentation_order_is_temporal_evidence, false);
  const observation = reading.verified_observation;
  const order = decision ? observation.partial_order : observation;
  assert.equal(order.display_order_is_temporal_evidence, false);
  const eventIds = observation.events.map(event => decision ? event.event_id : event.id);
  const eventBindings = reading.bindings.filter(binding => binding.kind === 'event');
  assert.deepEqual(eventBindings.map(binding => binding.event_id).sort(), eventIds.slice().sort());
  assert.equal(eventBindings.length, observation.event_count);
  for (const binding of eventBindings) {
    const event = observation.events.find(row => (decision ? row.event_id : row.id) === binding.event_id);
    assert.equal(binding.binding_id, event.binding_id);
    assert.ok(binding.display_label.includes(event.evidence.text));
    assert.ok(binding.display_label.includes(event.evidence.source_sha256));
    assert.ok(binding.display_label.includes('Occurrence: ' + event.event_time.status));
    assert.ok(binding.display_label.includes('Recording: ' + event.recording_time.status));
    assert.ok(binding.display_label.includes('factual occurrence not verified'));
  }
  assert.deepEqual(reading.relationships.map(edgeKey).sort(), order.edges.map(edgeKey).sort());
  const byEvent = new Map(eventBindings.map(binding => [binding.event_id, binding.id]));
  for (const edge of reading.relationships) {
    assert.equal(edge.from_id, byEvent.get(edge.before_event_id));
    assert.equal(edge.to_id, byEvent.get(edge.after_event_id));
    assert.ok(edge.meaning.includes(edge.kind + ' strict precedence'));
    assert.ok(edge.meaning.includes('not causation'));
  }
  if (observation.event_count === 0) {
    assert.equal(reading.bindings.length, 1);
    assert.equal(reading.bindings[0].kind, 'status');
    assert.equal(reading.bindings[0].event_id, null);
    assert.equal(reading.bindings[0].binding_id, null);
    assert.deepEqual(reading.relationships, []);
    assert.deepEqual(order.pairs, []);
    assert.equal(observation.family_concern_status, 'not_documented_at_cutoff');
  }
  if (decision) {
    for (const key of ['timeline', 'entitlements', 'labels', 'sources', 'clock_assertions', 'amendments']) {
      assert.equal(Object.hasOwn(observation, key), false);
      assert.equal(Object.hasOwn(reading, key), false);
    }
    assert.equal(reading.scope.recipient_id, observation.recipient_id);
    assert.equal(reading.scope.cutoff_utc, observation.cutoff_utc);
    for (const marker of hiddenMarkers) assert.equal(JSON.stringify(view).includes(marker), false);
  }
  const diagram = await mermaid.mermaidAPI.getDiagramFromText(view.mermaid);
  assert.equal(diagram.type, 'flowchart-v2');
  assert.equal(diagram.db.getDirection(), 'TB');
  assert.deepEqual([...diagram.db.getVertices()].map(([id, vertex]) => [id, literal(vertex.text)]),
    reading.bindings.map(binding => [binding.id, binding.display_label]));
  assert.deepEqual(diagram.db.getEdges().map(edge => [edge.start, edge.end, literal(edge.text), edge.stroke]),
    reading.relationships.map(edge => [edge.from_id, edge.to_id, edge.meaning, 'dotted']));
  // This is actual parser/DOM decoding. Genuine SVG geometry remains hosted-only.
});

test('temporal fixtures discriminate transitive pairs, conflicting clocks and an inconsistent self-edge', async () => {
  const partial = await load('timeline_partial_order.json');
  const order = partial.reading.verified_observation;
  const transitive = order.pairs.find(pair => pair.basis.length === 1 && pair.basis[0] === 'transitive');
  assert.ok(transitive, 'required independent transitive-only pair');
  assert.equal(order.edges.some(edge =>
    (edge.before_event_id === transitive.left_event_id && edge.after_event_id === transitive.right_event_id) ||
    (edge.before_event_id === transitive.right_event_id && edge.after_event_id === transitive.left_event_id)), false);
  const uncertain = await load('timeline_uncertainty.json');
  assert.ok(uncertain.reading.verified_observation.events.some(event => event.event_time.status === 'conflicting'));
  const inconsistent = await load('timeline_inconsistent.json');
  const contradictoryOrder = inconsistent.reading.verified_observation;
  assert.equal(contradictoryOrder.consistency.status, 'inconsistent');
  assert.equal(contradictoryOrder.display_order, null);
  assert.deepEqual(contradictoryOrder.pairs, []);
  assert.equal(inconsistent.reading.relationships.length, 1);
  assert.equal(inconsistent.reading.relationships[0].from_id, inconsistent.reading.relationships[0].to_id);
});
