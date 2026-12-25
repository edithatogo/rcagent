import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { JSDOM } from 'jsdom';
import { validateCanonicalView, canonicalSourceKind } from '../dist/canonical-view.js';

const dom = new JSDOM('<!doctype html><html><body></body></html>');
globalThis.window = dom.window;
globalThis.document = dom.window.document;
const { default: mermaid } = await import('mermaid');
const { decodeEntities } = await import('mermaid/dist/chunks/mermaid.core/chunk-OWCVCYLK.mjs');

function literal(value) {
  const parsed = new dom.window.DOMParser().parseFromString('<text>' + decodeEntities(value) + '</text>', 'image/svg+xml');
  assert.equal(parsed.querySelector('parsererror'), null);
  return parsed.documentElement.textContent;
}

test('Python London 2024 fixture preserves source accounts, questions and every declared relationship', async () => {
  const view = JSON.parse(await readFile(new URL('../examples/canonical/london_2024.json', import.meta.url), 'utf8'));
  assert.equal(view.method, 'london_protocol');
  assert.equal(view.profile, 'london-protocol-2024-accounts-1');
  assert.deepEqual(await validateCanonicalView(view), view);
  assert.equal(canonicalSourceKind(view.mermaid), 'flowchart');
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', flowchart: { htmlLabels: false } });
  const diagram = await mermaid.mermaidAPI.getDiagramFromText(view.mermaid);
  assert.equal(diagram.type, 'flowchart-v2');
  const reading = view.reading;
  assert.deepEqual([...diagram.db.getVertices()].map(([id, vertex]) => [id, literal(vertex.text)]),
    reading.bindings.map(binding => [binding.id, binding.display_label]));
  assert.deepEqual(diagram.db.getEdges().map(edge => [edge.start, edge.end, literal(edge.text), edge.stroke]),
    reading.relationships.map(edge => [edge.from_id, edge.to_id, edge.meaning, 'dotted']));
  const categories = reading.bindings.filter(binding => binding.kind === 'category');
  assert.equal(categories.length, 8);
  assert.deepEqual(categories.map(binding => binding.taxonomy_id), [
    'patient_factors', 'individual_staff_factors', 'task', 'team_factors',
    'work_environmental_factors', 'electronic_information_systems_technology',
    'organisational_management_cultural_factors', 'institutional_context_factors',
  ]);
  const factors = reading.bindings.filter(binding => binding.kind === 'factor');
  assert.equal(new Set(factors.map(binding => binding.canonical_id)).size, factors.length);
  assert.equal(factors.length, reading.unique_factor_count);
  assert.ok(reading.placement_count > reading.classified_factor_count);
  assert.ok(reading.questions_without_supplied_response_ids.length > 0);
  assert.ok(reading.unattributed_account_statement_ids.length > 0);
  assert.ok(reading.unassociated_account_statement_ids.length > 0);
  assert.ok(reading.canonical_relationship_count > 0);
  const spec = reading.method_spec;
  assert.ok(spec.accounts.length >= 2);
  assert.ok(spec.accounts.some(account => account.participant_role_id === null));
  assert.ok(spec.questions.some(question => question.response_statement_ids.length === 0));
  assert.ok(spec.alternatives.length > 0);
  const statements = new Map(reading.canonical_record.statements.map(statement => [statement.statement_id, statement]));
  for (const account of spec.accounts) {
    const statement = statements.get(account.statement_id);
    assert.equal(statement.kind, 'reported_account');
    const binding = reading.bindings.find(row => row.canonical_id === account.statement_id);
    assert.ok(binding.display_label.includes(statement.text));
    assert.ok(binding.display_label.includes(statement.provenance.author_role_id));
    assert.ok(binding.display_label.includes(statement.provenance.recorded_at));
  }
  assert.ok(spec.accounts.some(account => account.participant_role_id !== null &&
    account.participant_role_id !== statements.get(account.statement_id).provenance.author_role_id));
});
