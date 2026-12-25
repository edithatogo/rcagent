import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { JSDOM } from 'jsdom';
import { canonicalSourceKind, validateCanonicalView } from '../dist/canonical-view.js';

const dom = new JSDOM('<!doctype html><html><body></body></html>');
globalThis.window = dom.window;
globalThis.document = dom.window.document;
const { default: mermaid } = await import('mermaid');
// Use the actual helper shipped with pinned Mermaid 12.4, not a replacement decoder.
const { decodeEntities } = await import('mermaid/dist/chunks/mermaid.core/chunk-OWCVCYLK.mjs');

test('actual Python action fixture retains its complete punctuation-bearing statement through the native flowchart parser', async () => {
  const fixture = JSON.parse(await readFile(new URL('../examples/canonical/action_traceability.json', import.meta.url), 'utf8'));
  assert.deepEqual(await validateCanonicalView(fixture), fixture);
  const policy = fixture.reading.canonical_record.statements.find(row => row.statement_id === 'statement-policy');
  assert.ok(policy && typeof policy.text === 'string');
  assert.ok(policy.text.includes('(synthetic literal field factor: workstyle:plan&review)'));
  mermaid.initialize({startOnLoad:false,securityLevel:'strict',flowchart:{htmlLabels:false}});
  const diagram = await mermaid.mermaidAPI.getDiagramFromText(fixture.mermaid);
  assert.equal(diagram.type, 'flowchart-v2');
  const labels = [...diagram.db.getVertices().values()].map(vertex => {
    const parsed = new dom.window.DOMParser().parseFromString('<text>' + decodeEntities(vertex.text) + '</text>', 'image/svg+xml');
    assert.equal(parsed.querySelector('parsererror'), null);
    return parsed.documentElement.textContent;
  });
  const candidates = labels.filter(label => label.startsWith('statement-policy | statements |'));
  assert.equal(candidates.length, 1);
  assert.ok(candidates[0].includes(policy.text), 'The complete canonical statement must survive literal encoding and parsing');
  // This checks actual parser/text fidelity. Browser geometry remains a hosted gate.
});


test('quoted flowchart labels preserve benign semicolon and encoded-colon prose', async () => {
  for (const [literal,label] of [
    ['role#58; style observations','role: style observations'],
    ['notes; style observations','notes; style observations'],
  ]) {
    const source = 'flowchart TB\nn0["' + literal + '"]\n';
    assert.equal(canonicalSourceKind(source), 'flowchart');
    mermaid.initialize({startOnLoad:false,securityLevel:'strict',flowchart:{htmlLabels:false}});
    const diagram = await mermaid.mermaidAPI.getDiagramFromText(source);
    const parsed = new dom.window.DOMParser().parseFromString(
      '<text>' + decodeEntities(diagram.db.getVertices().get('n0').text) + '</text>', 'image/svg+xml');
    assert.equal(parsed.documentElement.textContent, label);
  }
});
