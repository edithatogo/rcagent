import test, { before, after } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdtemp, readFile, readdir, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { JSDOM } from 'jsdom';
import { parsePedigree } from '@rcagent/mermaid-clinical-diagrams';
import {
  validateInterpretationInstrument, assertReviewRuntime, assertUnchangedReviewSource, prepareInterpretationReview,
} from '../scripts/prepare-interpretation-review.mjs';

const root = new URL('../', import.meta.url);
const load = async path => JSON.parse(await readFile(new URL(path, root), 'utf8'));
const instrument = await load('qualification/interpretation-cases.json');
const key = await load('qualification/expected-readings.json');
const contract = await load('qualification/interpretation-contract.json');
const metadata = await load('package.json');
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
// Independent fixed inventory/choices; never obtained from production output or the editable contract.
const expected = {
  'uncertainty-and-roles': ['b', 'c', 'b', 'b'], 'multiple-births': ['c', 'a', 'b'],
  'adoption-and-support': ['a', 'b', 'c'], 'assisted-reproduction': ['b', 'c', 'a'],
  'pregnancy-outcomes': ['a', 'b', 'c'], 'condition-observations': ['b', 'a', 'c', 'b'],
  'dates-and-history': ['b', 'a', 'c'], 'alternative-parentage': ['b', 'a', 'c'],
};
const expectedEvidence = {
  preparation: 'executed_native_rendering_only', readerObservations: 'none_collected',
  clinicalQualification: 'not_established', deploymentApproval: 'not_granted', patientDataAuthority: 'not_granted',
};
const requirementIds = ['PED-REVIEW-001', 'PED-REVIEW-002', 'PED-REVIEW-003', 'PED-REVIEW-004'];
let temporary, output, receipt;
before(async () => {
  temporary = await mkdtemp(join(tmpdir(), 'pedigree-interpretation-'));
  output = join(temporary, 'review');
  receipt = await prepareInterpretationReview(output);
});
after(async () => { if (temporary) await rm(temporary, { recursive: true, force: true }); });
const model = id => parsePedigree(instrument.cases.find(item => item.id === id).source);
const person = (document, id) => document.persons.find(item => item.id === id);
const relation = (document, id) => document.parentages.find(item => item.id === id);

const handlers = {
  'PED-REVIEW-001': async t => {
    assert.equal(validateInterpretationInstrument(instrument, key), true);
    assert.deepEqual(instrument.cases.map(item => item.id), Object.keys(expected));
    assert.equal(key.expectedReadings.length, 26);
    for (const item of instrument.cases) {
      assert.deepEqual(item.questions.map(question => key.expectedReadings.find(reading => reading.questionId === question.id).choiceId), expected[item.id]);
      assert.equal(model(item.id).dataClassification, 'synthetic');
    }
    const uncertain = model('uncertainty-and-roles');
    assert.equal(uncertain.probandId, 'C'); assert.equal(uncertain.consultandId, 'A');
    assert.equal(relation(uncertain, 'AC').certainty, 'uncertain');
    assert.equal(uncertain.parentages.some(item => item.parentId === 'B'), false);
    assert.deepEqual(uncertain.parentages.filter(item => item.parentId === null).map(item => [item.id, item.childId]), [['UC', 'C'], ['UD', 'D']]);
    const births = model('multiple-births');
    assert.deepEqual(births.multipleBirths.map(item => [item.id, item.memberIds, item.zygosity]), [
      ['MIX', ['C', 'D', 'E'], 'mixed'], ['UNKNOWN', ['F', 'G'], 'unknown'],
    ]);
    assert.deepEqual(births.multipleBirths[0].monozygoticSubgroups, [['C', 'E']]);
    const adoption = model('adoption-and-support');
    assert.deepEqual(adoption.parentages.map(item => [item.id, item.kind]), [['AC', 'genetic'], ['BC', 'adoptive'], ['DF', 'foster'], ['EF', 'social']]);
    assert.equal(person(adoption, 'C').adoption.status, 'adopted-in'); assert.equal(person(adoption, 'F').adoption, undefined);
    const art = model('assisted-reproduction');
    assert.equal(relation(art, 'AE').donor, true); assert.equal(relation(art, 'BE').donor, false);
    assert.equal(relation(art, 'CE').gestationalRole, 'carrier'); assert.equal(relation(art, 'DE').kind, 'social');
    assert.equal(art.unions.length, 0);
    const outcomes = model('pregnancy-outcomes');
    assert.deepEqual(outcomes.persons.map(item => item.reproductiveOutcome.status), ['ongoing', 'spontaneous-loss', 'termination', 'ectopic', 'stillbirth']);
    assert.ok(outcomes.persons.every(item => item.reproductiveOutcome.gestationalAge === undefined && item.lifeStatus === undefined));
    const findings = person(model('condition-observations'), 'A');
    assert.deepEqual(findings.findings.map(item => [item.conditionId, item.status, item.carrierStatus, item.clinicalStatus]), [
      ['K', 'present', 'carrier', 'symptomatic'], ['L', 'present', 'non-carrier', 'presymptomatic'], ['M', 'unknown', undefined, undefined],
    ]);
    assert.equal(findings.molecularResults[0].variant, 'c.1A>G');
    const history = model('dates-and-history');
    assert.deepEqual(person(history, 'A').age, { status: 'unknown', sourceRefs: ['AGE'], asOf: { status: 'reported', value: '2026-11-12', sourceRefs: ['DATE'] } });
    assert.equal(history.unions[0].termination.status, 'divorced'); assert.equal(history.unions[0].termination.date.value, '2024');
    assert.deepEqual(model('alternative-parentage').parentages.map(item => [item.id, item.hypothesisId, item.certainty]), [
      ['AC', 'H1', 'uncertain'], ['BC', 'H2', 'uncertain'], ['DC', undefined, 'reported'],
    ]);
    const mutations = [
      ['missing case', input => input.cases.pop(), /eight cases/u],
      ['duplicate case', input => { input.cases[1].id = input.cases[0].id; }, /duplicate case/u],
      ['duplicate question', input => input.cases[0].questions.push(structuredClone(input.cases[0].questions[0])), /duplicate question/u],
      ['duplicate choice', input => { input.cases[0].questions[0].choices[1].id = 'a'; }, /duplicate choice/u],
      ['inline answer', input => { input.cases[0].questions[0].expectedAnswer = 'b'; }, /unsupported fields/u],
      ['clinical declaration', input => { input.cases[0].source = input.cases[0].source.replace('data synthetic', 'data clinical'); }, /[Cc]linical|[Ss]ynthetic|[Aa]dmission|[Vv]alidation/u],
    ];
    for (const [name, mutate, error] of mutations) await t.test(name, () => {
      const input = structuredClone(instrument); mutate(input);
      assert.throws(() => validateInterpretationInstrument(input, key), error);
    });
    for (const [name, mutate, error] of [
      ['missing reading', input => input.expectedReadings.pop(), /Incomplete/u],
      ['duplicate reading', input => input.expectedReadings.push(input.expectedReadings[0]), /duplicate/u],
      ['unbound reading', input => { input.expectedReadings[0].questionId = 'unbound'; }, /unbound/u],
      ['unknown choice', input => { input.expectedReadings[0].choiceId = 'z'; }, /Invalid/u],
    ]) await t.test(name, () => {
      const input = structuredClone(key); mutate(input);
      assert.throws(() => validateInterpretationInstrument(instrument, input), error);
    });
  },
  'PED-REVIEW-002': async () => {
    assert.equal(receipt.status, 'prepared');
    assert.equal(receipt.package.version, metadata.version); assert.equal(receipt.package.contractVersion, '0.3.0');
    assert.deepEqual(receipt.caseIds, Object.keys(expected)); assert.deepEqual(receipt.themes, ['default', 'dark']);
    assert.deepEqual(receipt.totals, { cases: 8, questions: 26, svgRenders: 16, warnings: 0 });
    assert.deepEqual(receipt.runtime, { node: process.version, mermaid: '13.0.0', core: '13.0.0' });
    assert.equal(receipt.execution.kind, process.env.GITHUB_ACTIONS === 'true' ? 'github-actions' : 'local');
    assert.equal(receipt.source.unchanged, true);
    assert.equal(receipt.source.digest, sha256(JSON.stringify(receipt.source.files)));
    for (const path of ['src/parser.mjs', 'src/renderer.mjs', 'src/admission.mjs', 'src/standalone.mjs', 'schema/pedigree.schema.json',
      'contract.json', 'package.json', 'index.d.ts', 'qualification/interpretation-cases.json', 'qualification/expected-readings.json',
      'qualification/interpretation-contract.json', 'docs/symbol-profile.md', 'docs/clinical-interpretation-exercise.md', 'scripts/prepare-interpretation-review.mjs']) {
      assert.ok(receipt.source.files.some(file => file.path === path), `${path} is bound`);
    }
    assert.equal(receipt.source.files.some(file => file.path === 'package-lock.json' || file.path.startsWith('test/')), false);
    for (const file of receipt.source.files) {
      const bytes = await readFile(new URL(file.path, root));
      assert.equal(file.sha256, sha256(bytes)); assert.equal(file.bytes, bytes.byteLength);
    }
    for (const artifact of receipt.artifacts) {
      const bytes = await readFile(join(output, artifact.path));
      assert.equal(artifact.sha256, sha256(bytes)); assert.equal(artifact.bytes, bytes.byteLength);
    }
    assert.deepEqual((await readdir(output)).sort(), [...receipt.artifacts.map(item => item.path), 'receipt.json'].sort());
    const observed = [];
    for (const render of receipt.renders) {
      observed.push(`${render.caseId}/${render.theme}`);
      const document = model(render.caseId);
      assert.equal(render.canonicalSha256, sha256(JSON.stringify(document)));
      const source = instrument.cases.find(item => item.id === render.caseId).source;
      assert.equal(render.input.sha256, sha256(source));
      const dom = new JSDOM(await readFile(join(output, render.output.path), 'utf8'), { contentType: 'image/svg+xml' });
      try {
        const svg = dom.window.document;
        const embedded = JSON.parse(svg.querySelector('desc.pedigree-source-metadata').textContent);
        assert.deepEqual(embedded.source, document); assert.equal(embedded.version, metadata.version);
        assert.equal(embedded.clinicalQualification, 'not-established');
        assert.ok(svg.querySelector('.pedigree-reading-alternative').textContent.length > 100);
        assert.equal(svg.querySelectorAll('.pedigree-person').length, document.persons.length);
        if (render.caseId === 'pregnancy-outcomes') {
          const find = id => svg.querySelector(`.pedigree-person[data-id="${id}"]`);
          assert.equal(find('B').querySelector('.pedigree-pregnancy-loss-slash'), null);
          assert.ok(find('C').querySelector('.pedigree-pregnancy-loss-slash'));
          assert.equal(find('D').querySelector('.pedigree-pregnancy-outcome').textContent, 'ECT');
          assert.equal(find('E').querySelector('.pedigree-pregnancy-outcome').textContent, 'SB');
        }
      } finally { dom.window.close(); }
    }
    assert.deepEqual(observed, Object.keys(expected).flatMap(id => ['default', 'dark'].map(theme => `${id}/${theme}`)));
    assert.doesNotThrow(() => assertReviewRuntime(metadata, { version: '13.0.0' }, { version: '13.0.0' }));
    assert.throws(() => assertReviewRuntime(metadata, { version: '12.0.0' }, { version: '13.0.0' }), /runtimes differ/u);
    assert.throws(() => assertReviewRuntime(metadata, { version: '13.0.0' }, { version: '12.0.0' }), /runtimes differ/u);
    assert.doesNotThrow(() => assertUnchangedReviewSource(receipt.source.files, structuredClone(receipt.source.files)));
    const drift = structuredClone(receipt.source.files); drift[0].sha256 = 'changed';
    assert.throws(() => assertUnchangedReviewSource(receipt.source.files, drift), /Source changed/u);
    assert.throws(() => assertUnchangedReviewSource(receipt.source.files, receipt.source.files.slice(1)), /Source changed/u);
  },
  'PED-REVIEW-003': async () => {
    const questions = JSON.parse(await readFile(join(output, 'questions.json'), 'utf8'));
    const responses = JSON.parse(await readFile(join(output, 'response-template.json'), 'utf8'));
    const preparedKey = JSON.parse(await readFile(join(output, 'reviewer-key.json'), 'utf8'));
    assert.deepEqual(receipt.evidence, expectedEvidence);
    assert.equal(responses.observationsStatus, 'none_collected');
    assert.deepEqual(responses.reviewer, { identifier: null, declaredRole: null, reviewedAt: null });
    assert.deepEqual(responses.caseContexts, Object.keys(expected).map(caseId => ({ caseId, theme: null, host: null, browser: null, readingMode: null })));
    assert.equal(responses.clinicalQualification, 'not_established');
    assert.equal(responses.deploymentApproval, 'not_granted'); assert.equal(responses.patientDataAuthority, 'not_granted');
    assert.equal(responses.sourceDigest, receipt.source.digest);
    assert.deepEqual(responses.answers, instrument.cases.flatMap(item => item.questions.map(question => ({ questionId: question.id, choiceId: null, comments: '' }))));
    assert.deepEqual(preparedKey, key);
    assert.equal(receipt.artifacts.find(item => item.path === 'reviewer-key.json').audience, 'reviewer');
    assert.equal(receipt.artifacts.find(item => item.path === 'response-template.json').audience, 'participant');
    assert.equal(JSON.stringify(questions).includes('expectedReadings'), false);
    assert.equal(JSON.stringify(questions).includes('rationale'), false);
    assert.equal(JSON.stringify(questions).includes('choiceId'), false);
    for (const item of questions.cases) {
      assert.deepEqual(Object.keys(item).sort(), ['diagrams', 'id', 'questions', 'title']);
      assert.deepEqual(item.questions, instrument.cases.find(source => source.id === item.id).questions);
    }
    const protocol = await readFile(join(output, 'protocol.md'), 'utf8');
    assert.match(protocol, /Deployment evidence template — all fields unrecorded/u);
    assert.match(protocol, /\*\*Not granted by this pack\*\*/u);
    assert.match(protocol, /must never be\nentered as human clinical responses/u);
  },
  'PED-REVIEW-004': async () => {
    const original = await readFile(join(output, 'receipt.json'));
    await assert.rejects(prepareInterpretationReview(output), { code: 'EEXIST' });
    assert.deepEqual(await readFile(join(output, 'receipt.json')), original);
    const script = new URL('scripts/prepare-interpretation-review.mjs', root);
    const fresh = join(temporary, 'cli-result');
    const execute = args => spawnSync(process.execPath, [script.pathname, ...args], { encoding: 'utf8', cwd: temporary, timeout: 30000 });
    const invalid = execute([fresh, 'unsupported-extra']);
    assert.equal(invalid.status, 1); assert.match(invalid.stderr, /Usage:/u);
    await assert.rejects(readFile(join(fresh, 'receipt.json')), { code: 'ENOENT' });
    const valid = execute([fresh]);
    assert.equal(valid.status, 0, valid.stderr);
    const separate = JSON.parse(await readFile(join(fresh, 'receipt.json'), 'utf8'));
    assert.equal(separate.source.digest, receipt.source.digest);
    assert.deepEqual(separate.totals, { cases: 8, questions: 26, svgRenders: 16, warnings: 0 });
    assert.deepEqual(separate.evidence, expectedEvidence);
    assert.equal(separate.source.files.some(item => item.path === 'package-lock.json' || item.path.startsWith('test/')), false);
    assert.equal(execute([fresh]).status, 1);
    assert.deepEqual(JSON.parse(await readFile(join(fresh, 'receipt.json'), 'utf8')), separate);
  },
};

function checkContract(value, registry) {
  assert.equal(value.schemaVersion, 1);
  assert.equal(value.contractId, 'pedigree-interpretation-review-v1');
  assert.equal(value.instrumentId, 'pedigree-interpretation-exercise-v1');
  assert.equal(value.implementationPath, 'scripts/prepare-interpretation-review.mjs');
  assert.equal(value.testPath, 'test/interpretation-review.test.mjs');
  assert.equal(value.caseManifest, 'qualification/interpretation-cases.json');
  assert.equal(value.expectedReadings, 'qualification/expected-readings.json');
  assert.deepEqual(value.requirements.map(item => item.id), requirementIds);
  assert.deepEqual(Object.keys(registry), requirementIds);
  assert.ok(Object.values(registry).every(handler => typeof handler === 'function'));
  assert.ok(value.requirements.every(item => item.guarantee && item.positive && item.negative));
  assert.deepEqual(value.evidenceStates, expectedEvidence);
}

test('interpretation companion contract binds independent handlers and authority states', async t => {
  checkContract(contract, handlers);
  for (const [name, mutation] of [
    ['missing contract version', value => { delete value.schemaVersion; }],
    ['unsupported contract version', value => { value.schemaVersion = 2; }],
    ['missing requirement', value => value.requirements.pop()],
    ['duplicate requirement', value => value.requirements.push(value.requirements[0])],
    ['unbound requirement', value => { value.requirements[0].id = 'PED-REVIEW-UNKNOWN'; }],
    ['promoted clinical state', value => { value.evidenceStates.clinicalQualification = 'qualified'; }],
    ['fabricated reader state', value => { value.evidenceStates.readerObservations = 'human_review_passed'; }],
    ['promoted deployment state', value => { value.evidenceStates.deploymentApproval = 'approved'; }],
  ]) await t.test(name, () => {
    const value = structuredClone(contract); mutation(value);
    assert.throws(() => checkContract(value, handlers), assert.AssertionError);
  });
  const missing = { ...handlers }; delete missing['PED-REVIEW-003'];
  assert.throws(() => checkContract(contract, missing), assert.AssertionError);
  assert.throws(() => checkContract(contract, { ...handlers, 'PED-REVIEW-003': null }), assert.AssertionError);
});
for (const [id, handler] of Object.entries(handlers)) test(id, handler);
