import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import test from 'node:test';
import { validateCanonicalMethodView } from '../dist/canonical-view.js';
import { parseDiagram } from '../dist/parser.js';
import { parseDomainstorytelling } from '../dist/domainstorytelling.js';

const HASH = `sha256:${'0'.repeat(64)}`;

async function seal(method, profile, mermaid, reading) {
  const envelope = {
    data_class: 'generated_synthetic',
    input_fingerprint: HASH,
    limitations: ['Generated synthetic test fixture.'],
    mermaid,
    method,
    profile,
    reading_json: JSON.stringify(reading),
    record_fingerprint: HASH,
    schema_version: 'investigation-view-1',
  };
  const digest = createHash('sha256').update(JSON.stringify(envelope)).digest('hex');
  return { ...envelope, reading, view_fingerprint: `sha256:${digest}` };
}

function makeBindings(model, relationshipKind) {
  const bindings = model.nodes.map(node => ({
    id: node.id,
    kind: node.type,
    declaration_id: node.id,
    canonical_id: node.attributes.canonicalId,
    display_label: node.label,
    attributes: node.attributes,
  }));
  const relationships = model.edges.map(edge => ({
    id: edge.id,
    from_id: edge.from,
    to_id: edge.to,
    kind: relationshipKind,
    status: edge.attributes.status,
    statement_id: edge.attributes.canonicalId,
    attributes: edge.attributes,
    meaning: edge.label,
  }));
  return { render_model: model, bindings, relationships };
}

test('validateCanonicalMethodView admits and validates eventtree canonical views', async () => {
  const mermaid = [
    'eventtree-beta',
    'title "Synthetic ETA"',
    'accTitle "Synthetic ETA"',
    'accDescr "Synthetic ETA description"',
    'option stages=["Detection"]',
    'node n0 initiating "Init" canonicalId="st-1"',
    'node n1 branch "Detect" canonicalId="st-2" stage=1 exhaustive=true',
    'node n2 outcome "Yes" canonicalId="st-3"',
    'node n3 outcome "No" canonicalId="st-4"',
    'edge e0 n0 -> n1 "start" canonicalId="st-1" status="hypothesis" probability=1',
    'edge e1 n1 -> n2 "yes" canonicalId="st-2" status="hypothesis" probability=0.8',
    'edge e2 n1 -> n3 "no" canonicalId="st-4" status="hypothesis" probability=0.2',
  ].join('\n');
  const model = parseDiagram(mermaid, 'eventtree');
  const view = await seal('eventtree', 'iec-eventtree-structure-1', mermaid, makeBindings(model, 'branch'));
  const result = await validateCanonicalMethodView(view);
  assert.equal(result.sourceKind, 'extension');
  assert.equal(result.analysis?.pathProbabilities?.n2, 0.8);
  const bad = await seal('other', 'iec-eventtree-structure-1', mermaid, makeBindings(model, 'branch'));
  await assert.rejects(() => validateCanonicalMethodView(bad), /ETA method, profile and source kind must agree/);
});

test('validateCanonicalMethodView admits and validates causalloop canonical views', async () => {
  const mermaid = [
    'causalloop-beta',
    'title "Synthetic CLD"',
    'accTitle "Synthetic CLD"',
    'accDescr "Synthetic CLD description"',
    'node n0 variable "A" canonicalId="st-1"',
    'node n1 variable "B" canonicalId="st-2"',
    'edge e0 n0 -> n1 "pos" canonicalId="st-3" sign="+" status="hypothesis"',
    'edge e1 n1 -> n0 "unk" canonicalId="st-4" sign="?" status="hypothesis"',
    'loop l0 e0 e1',
  ].join('\n');
  const model = parseDiagram(mermaid, 'causalloop');
  const view = await seal('causalloop', 'system-dynamics-cld-1', mermaid, makeBindings(model, 'influence'));
  const result = await validateCanonicalMethodView(view);
  assert.equal(result.analysis?.loops?.l0, 'unknown');
  const bad = await seal('causalloop', 'wrong', mermaid, makeBindings(model, 'influence'));
  await assert.rejects(() => validateCanonicalMethodView(bad), /CLD method, profile and source kind must agree/);
});

test('validateCanonicalMethodView admits and validates fram canonical views', async () => {
  const mermaid = [
    'fram-beta',
    'title "Synthetic FRAM"',
    'accTitle "Synthetic FRAM"',
    'accDescr "Synthetic FRAM description"',
    'node n0 function "F1" canonicalId="st-1" input="I" output="O" precondition="P" resource="R" control="C" time="T"',
    'node n1 function "F2" canonicalId="st-2" input="O" output="O2" precondition="P2" resource="R2" control="C2" time="T2"',
    'edge e0 n0 -> n1 "couple" canonicalId="st-3" fromAspect="O" toAspect="I" status="hypothesis"',
  ].join('\n');
  const model = parseDiagram(mermaid, 'fram');
  const view = await seal('fram', 'hollnagel-fram-coupling-1', mermaid, makeBindings(model, 'coupling'));
  const result = await validateCanonicalMethodView(view);
  assert.equal(result.model?.kind, 'fram');
  const bad = await seal('fram', 'wrong', mermaid, makeBindings(model, 'coupling'));
  await assert.rejects(() => validateCanonicalMethodView(bad), /FRAM method, profile and source kind must agree/);
});

test('validateCanonicalMethodView admits and validates xmrchart canonical views', async () => {
  const mermaid = [
    'xmrchart-beta',
    'title "Synthetic XmR"',
    'accTitle "Synthetic XmR"',
    'accDescr "Synthetic XmR description"',
    'option measure="individual" units="min" baselineStable=false denominator="none" rule="three_sigma"',
    'series "Latency" 10 12 11 13 12 null 14',
    'baseline 5',
  ].join('\n');
  const model = parseDiagram(mermaid, 'xmrchart');
  const view = await seal('xmrchart', 'wheeler-xmr-monitoring-1', mermaid, { render_model: model });
  const result = await validateCanonicalMethodView(view);
  assert.equal(result.analysis?.xmr?.baseline, 5);
  assert.equal(result.analysis?.xmr?.movingRanges[5], null);
  const bad = await seal('xmrchart', 'wrong', mermaid, { render_model: model });
  await assert.rejects(() => validateCanonicalMethodView(bad), /XmR method, profile and source kind must agree/);
});

test('validateCanonicalMethodView admits and validates domainstorytelling canonical views', async () => {
  const mermaid = [
    'domainstorytelling-beta',
    'title "Synthetic DST"',
    'accTitle "Synthetic DST"',
    'accDescr "Synthetic DST description"',
    'option mode="as_done"',
    'node n0 actor "Clinician" icon="person"',
    'node n1 work_object "Note" icon="document"',
    'node n2 activity "Writes" step=1 mode="as_done" sentenceId="s1"',
    'edge e0 n0 -> n2 "acts" kind="subject"',
    'edge e1 n2 -> n1 "on" kind="object"',
  ].join('\n');
  const model = parseDomainstorytelling(mermaid);
  const view = await seal('domainstorytelling', 'domain-storytelling-narrative-1', mermaid, { render_model: model });
  const result = await validateCanonicalMethodView(view);
  assert.equal(result.model?.kind, 'domainstorytelling');
  const bad = await seal('domainstorytelling', 'wrong', mermaid, { render_model: model });
  await assert.rejects(() => validateCanonicalMethodView(bad), /Domain Storytelling method, profile and source kind must agree/);
});

test('validateCanonicalMethodView admits and validates bpmn canonical views', async () => {
  const mermaid = [
    'bpmn-beta LR',
    'title Synthetic BPMN',
    'accTitle: Synthetic BPMN',
    'accDescr: Synthetic BPMN description',
    'start n0 "Start"',
    'user task n1 "Review"',
    'end n2 "End"',
    'n0 --> n1 --> n2',
  ].join('\n');
  const view = await seal('bpmn', 'bpmn-review-process-1', mermaid, { direction: 'LR' });
  const result = await validateCanonicalMethodView(view);
  assert.equal(result.model?.kind, 'bpmn');
  const bad = await seal('bpmn', 'wrong', mermaid, { direction: 'LR' });
  await assert.rejects(() => validateCanonicalMethodView(bad), /BPMN method, profile and source kind must agree/);
});
