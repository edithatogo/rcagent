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
const filenames = ['bowtie_clinical.json', 'bowtie_sre.json'];
const expectedKinds = ['hazard', 'top_event', 'threat', 'consequence', 'escalation_factor',
  'preventive_control', 'recovery_control', 'escalation_factor_control'];

for (const filename of filenames) test(filename + ' retains every supplied role, control and escalation association through native Mermaid', async () => {
  const view = await load(filename);
  assert.equal(view.method, 'bowtie');
  assert.equal(view.profile, 'caa-bowtie-elements-1');
  assert.equal(view.reading.presentation, 'flowchart');
  assert.equal(canonicalSourceKind(view.mermaid), 'flowchart');
  assert.deepEqual(await validateCanonicalView(view), view);
  const { method_spec: spec, bindings, relationships } = view.reading;
  assert.deepEqual([...new Set(bindings.map(b => b.kind))].sort(), expectedKinds.slice().sort());
  const declared = new Map([...spec.elements, ...spec.controls].map(row => [row.id, row]));
  assert.equal(bindings.length, declared.size);
  assert.equal(view.reading.control_placement_count, spec.controls.length);
  assert.equal(view.reading.unique_barrier_count, spec.barriers.length);
  const actualNodes = new Map(bindings.map(b => [b.declaration_id, b]));
  for (const binding of bindings) {
    const row = declared.get(binding.declaration_id);
    assert.ok(row);
    assert.equal(binding.kind, row.kind);
    if (Object.hasOwn(row, 'barrier_id')) {
      assert.equal(binding.canonical_id, null);
      assert.equal(binding.barrier_id, row.barrier_id);
      assert.equal(binding.status, row.status);
      assert.deepEqual(binding.functions, row.functions);
    } else {
      assert.equal(binding.canonical_id, row.statement_id);
    }
  }
  const sourceLinks = new Map(spec.links.map(link => [link.id, link]));
  assert.equal(relationships.length, sourceLinks.size);
  for (const edge of relationships) {
    const row = sourceLinks.get(edge.source_link_id);
    assert.ok(row);
    assert.equal(edge.from_id, actualNodes.get(row.from_id).id);
    assert.equal(edge.to_id, actualNodes.get(row.to_id).id);
    assert.equal(edge.kind, row.kind);
    assert.equal(edge.status, row.status);
    assert.equal(edge.author_role_id, row.author_role_id);
    assert.deepEqual(edge.basis_statement_ids, row.basis_statement_ids);
    assert.deepEqual(edge.counterevidence_statement_ids, row.counterevidence_statement_ids);
    assert.equal(edge.uncertainty, row.uncertainty ?? null);
    if (edge.kind === 'degrades') {
      assert.equal(actualNodes.get(row.from_id).kind, 'escalation_factor');
      assert.ok(['preventive_control', 'recovery_control'].includes(actualNodes.get(row.to_id).kind));
    }
    if (edge.kind === 'manages_escalation') {
      assert.equal(actualNodes.get(row.from_id).kind, 'escalation_factor_control');
      assert.equal(actualNodes.get(row.to_id).kind, 'escalation_factor');
    }
  }
  assert.ok(spec.controls.some(control => control.counterevidence_statement_ids.length > 0));
  for (const flag of ['findings_promoted', 'causation_established', 'chronology_inferred',
    'control_sequence_inferred', 'and_or_logic_inferred', 'probability_estimated',
    'effectiveness_inferred', 'independent_controls_assumed', 'action_state_changed']) {
    assert.equal(view.reading[flag], false);
  }
  const diagram = await mermaid.mermaidAPI.getDiagramFromText(view.mermaid);
  assert.equal(diagram.type, 'flowchart-v2');
  assert.equal(diagram.db.getDirection(), 'LR');
  assert.deepEqual([...diagram.db.getVertices()].map(([id, vertex]) => [id, literal(vertex.text)]),
    bindings.map(binding => [binding.id, binding.display_label]));
  assert.deepEqual(diagram.db.getEdges().map(edge => [edge.start, edge.end, literal(edge.text), edge.stroke]),
    relationships.map(edge => [edge.from_id, edge.to_id, edge.meaning, 'dotted']));
  // Actual parser/DOM decoding only; real SVG geometry is a hosted browser gate.
});

test('clinical and SRE fixtures retain separate canonical case scope', async () => {
  const [clinical, sre] = await Promise.all(filenames.map(load));
  assert.notEqual(clinical.reading.canonical_record.case_id, sre.reading.canonical_record.case_id);
  assert.notEqual(clinical.record_fingerprint, sre.record_fingerprint);
  assert.notDeepEqual(clinical.reading.canonical_record, sre.reading.canonical_record);
  // Local method IDs may repeat across cases. The consumer performs no global join.
});
