/** Prepare an original synthetic reading exercise; this does not collect or qualify readers. */
import { createHash } from 'node:crypto';
import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createMermaid } from 'mermaid';
import { parsePedigree, registerClinicalDiagrams, renderStandalonePedigree } from '../src/index.mjs';

const packageRoot = fileURLToPath(new URL('../', import.meta.url));
const instrumentId = 'pedigree-interpretation-exercise-v1';
const themes = ['default', 'dark'];
const hash = value => createHash('sha256').update(value).digest('hex');
const json = value => `${JSON.stringify(value, null, 2)}\n`;
const nonempty = value => typeof value === 'string' && value.trim().length > 0;
const readJson = async path => JSON.parse(await readFile(resolve(packageRoot, path), 'utf8'));

function exactKeys(value, expected, label) {
  if (!value || typeof value !== 'object' || Array.isArray(value) ||
      JSON.stringify(Object.keys(value).sort()) !== JSON.stringify([...expected].sort())) {
    throw new Error(`${label} has missing or unsupported fields`);
  }
}

/** Validate bindings only. Expected readings are fixed authored data, never derived from rendering. */
export function validateInterpretationInstrument(instrument, key) {
  exactKeys(instrument, ['schemaVersion', 'instrumentId', 'notationProfile', 'purpose', 'cases'], 'Instrument');
  exactKeys(key, ['schemaVersion', 'instrumentId', 'authorship', 'expectedReadings'], 'Expected readings');
  if (instrument.schemaVersion !== 1 || key.schemaVersion !== 1 ||
      instrument.instrumentId !== instrumentId || key.instrumentId !== instrumentId ||
      instrument.notationProfile !== 'nsgc-pedigree-2008-2022-2025corr' ||
      instrument.purpose !== 'synthetic-interpretation-review-preparation' || !nonempty(key.authorship)) {
    throw new Error('Unsupported interpretation instrument identity or purpose');
  }
  if (!Array.isArray(instrument.cases) || instrument.cases.length !== 8 || !Array.isArray(key.expectedReadings)) {
    throw new Error('Interpretation inventory requires eight cases and a fixed reading key');
  }
  const caseIds = new Set();
  const questions = new Map();
  for (const item of instrument.cases) {
    exactKeys(item, ['id', 'title', 'source', 'questions'], 'Case');
    if (typeof item.id !== 'string' || !/^[a-z][a-z0-9-]{0,63}$/u.test(item.id) ||
        caseIds.has(item.id) || !nonempty(item.title) || !nonempty(item.source) ||
        !Array.isArray(item.questions) || item.questions.length === 0) throw new Error('Invalid or duplicate case');
    caseIds.add(item.id);
    const document = parsePedigree(item.source);
    if (document.dataClassification !== 'synthetic' || document.sources.some(source => source.kind !== 'synthetic-fixture')) {
      throw new Error('Interpretation cases require original synthetic data');
    }
    for (const question of item.questions) {
      exactKeys(question, ['id', 'prompt', 'choices'], 'Question');
      if (typeof question.id !== 'string' || !question.id.startsWith(`${item.id}.`) ||
          questions.has(question.id) || !nonempty(question.prompt) ||
          !Array.isArray(question.choices) || question.choices.length !== 3) throw new Error('Invalid or duplicate question');
      const choices = new Set();
      for (const choice of question.choices) {
        exactKeys(choice, ['id', 'label'], 'Choice');
        if (typeof choice.id !== 'string' || !/^[a-z]$/u.test(choice.id) || choices.has(choice.id) || !nonempty(choice.label)) {
          throw new Error('Invalid or duplicate choice');
        }
        choices.add(choice.id);
      }
      questions.set(question.id, choices);
    }
  }
  const answered = new Set();
  for (const reading of key.expectedReadings) {
    exactKeys(reading, ['questionId', 'choiceId', 'rationale'], 'Expected reading');
    if (!questions.get(reading.questionId)?.has(reading.choiceId) || answered.has(reading.questionId) || !nonempty(reading.rationale)) {
      throw new Error('Invalid, duplicate or unbound expected reading');
    }
    answered.add(reading.questionId);
  }
  if (answered.size !== questions.size) throw new Error('Incomplete expected reading key');
  return true;
}

export function assertReviewRuntime(metadata, mermaidPackage, corePackage) {
  if (mermaidPackage.version !== metadata.peerDependencies.mermaid ||
      corePackage.version !== metadata.peerDependencies['@mermaid-js/core']) {
    throw new Error('Installed review runtimes differ from the exact declared peer versions');
  }
}

export function assertUnchangedReviewSource(before, after) {
  if (JSON.stringify(before) !== JSON.stringify(after)) {
    throw new Error('Source changed during interpretation preparation; no completion receipt was written');
  }
}

async function filesBelow(path) {
  const entries = await readdir(resolve(packageRoot, path), { withFileTypes: true });
  const files = [];
  for (const entry of entries.sort((a, b) => a.name.localeCompare(b.name, 'en'))) {
    const child = `${path}/${entry.name}`;
    if (entry.isDirectory()) files.push(...await filesBelow(child));
    else if (entry.isFile()) files.push(child);
    else throw new Error(`Source identity requires ordinary files: ${child}`);
  }
  return files;
}

async function sourceIdentity() {
  const paths = [
    ...await filesBelow('src'), ...await filesBelow('schema'), ...await filesBelow('qualification'),
    'package.json', 'contract.json', 'index.d.ts', 'docs/symbol-profile.md',
    'docs/clinical-interpretation-exercise.md', 'scripts/prepare-interpretation-review.mjs',
  ].sort();
  const files = await Promise.all(paths.map(async path => {
    const bytes = await readFile(resolve(packageRoot, path));
    return { path, bytes: bytes.byteLength, sha256: hash(bytes) };
  }));
  return { algorithm: 'sha256', digest: hash(JSON.stringify(files)), files };
}

function executionContext() {
  if (process.env.GITHUB_ACTIONS !== 'true') return { kind: 'local', githubSha: null, runId: null, runAttempt: null, repository: null };
  const { CI, GITHUB_SHA, GITHUB_RUN_ID, GITHUB_RUN_ATTEMPT, GITHUB_REPOSITORY } = process.env;
  if (CI !== 'true' || !/^[0-9a-f]{40}$/u.test(GITHUB_SHA ?? '') || !/^\d+$/u.test(GITHUB_RUN_ID ?? '') ||
      !/^\d+$/u.test(GITHUB_RUN_ATTEMPT ?? '') || !/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/u.test(GITHUB_REPOSITORY ?? '')) {
    throw new Error('Hosted review preparation requires complete native GitHub Actions identity');
  }
  return { kind: 'github-actions', githubSha: GITHUB_SHA, runId: GITHUB_RUN_ID,
    runAttempt: GITHUB_RUN_ATTEMPT, repository: GITHUB_REPOSITORY };
}

export async function prepareInterpretationReview(destination = 'artifacts/interpretation-review') {
  const startedAt = new Date().toISOString();
  const execution = executionContext();
  const source = await sourceIdentity();
  const instrument = await readJson('qualification/interpretation-cases.json');
  const key = await readJson('qualification/expected-readings.json');
  validateInterpretationInstrument(instrument, key);
  const metadata = await readJson('package.json');
  const contract = await readJson('contract.json');
  const mermaidPackage = JSON.parse(await readFile(new URL(import.meta.resolve('mermaid/package.json')), 'utf8'));
  const corePackage = JSON.parse(await readFile(new URL(import.meta.resolve('@mermaid-js/core/package.json')), 'utf8'));
  assertReviewRuntime(metadata, mermaidPackage, corePackage);
  const output = resolve(destination);
  await mkdir(dirname(output), { recursive: true });
  await mkdir(output); // Reusing a directory would risk mixing different review versions.
  const artifacts = [];
  async function emit(path, content, audience) {
    const bytes = Buffer.from(content, 'utf8');
    await writeFile(resolve(output, path), bytes, { flag: 'wx' });
    const artifact = { path, bytes: bytes.byteLength, sha256: hash(bytes), audience };
    artifacts.push(artifact);
    return artifact;
  }
  const mermaid = createMermaid();
  await registerClinicalDiagrams(mermaid);
  const renders = [];
  const questions = { schemaVersion: 1, instrumentId, cases: [] };
  const responses = {
    schemaVersion: 1, instrumentId, sourceDigest: source.digest, observationsStatus: 'none_collected',
    reviewer: { identifier: null, declaredRole: null, reviewedAt: null },
    caseContexts: instrument.cases.map(item => ({ caseId: item.id, theme: null, host: null, browser: null, readingMode: null })),
    answers: [], clinicalQualification: 'not_established', deploymentApproval: 'not_granted', patientDataAuthority: 'not_granted',
  };
  const guide = ['# Original synthetic pedigree interpretation exercise', '',
    'Preparation only: no reader observations or clinical qualification are established.', '',
    'Use the production diagram and/or its reading alternative. Record each case reading mode, theme and host/browser in response-template.json.',
    'Read the supplied meaning without calculating clinical conclusions. Record uncertainty or disagreement in comments.',
    'The coordinator retains reviewer-key.json and source files separately until responses are recorded.', ''];
  for (const item of instrument.cases) {
    const input = await emit(`${item.id}.mmd`, item.source, 'reviewer-source');
    const diagrams = {};
    for (const theme of themes) {
      const result = await renderStandalonePedigree(mermaid, `review-${item.id}-${theme}`, item.source, theme);
      if (result.warnings.length) throw new Error(`Interpretation case ${item.id} has native rendering warnings`);
      const artifact = await emit(`${item.id}-${theme}.svg`, `${result.svg}\n`, 'participant');
      diagrams[theme] = artifact.path;
      renders.push({ caseId: item.id, theme, input, output: artifact, canonicalSha256: hash(JSON.stringify(result.document)),
        diagramType: result.diagramType, warnings: result.warnings });
    }
    questions.cases.push({ id: item.id, title: item.title, diagrams, questions: item.questions });
    guide.push(`## ${item.title}`, '', `[Default diagram](${diagrams.default}) · [Dark diagram](${diagrams.dark})`, '');
    for (const question of item.questions) {
      responses.answers.push({ questionId: question.id, choiceId: null, comments: '' });
      guide.push(`### ${question.id}`, '', question.prompt, '', ...question.choices.map(choice => `- ${choice.id}: ${choice.label}`), '');
    }
  }
  await emit('questions.json', json(questions), 'participant');
  await emit('response-template.json', json(responses), 'participant');
  await emit('participant-guide.md', `${guide.join('\n')}\n`, 'participant');
  await emit('reviewer-key.json', json(key), 'reviewer');
  await emit('protocol.md', await readFile(resolve(packageRoot, 'docs/clinical-interpretation-exercise.md'), 'utf8'), 'coordinator');
  assertUnchangedReviewSource(source, await sourceIdentity());
  const receipt = {
    schemaVersion: 1, instrumentId, contractId: 'pedigree-interpretation-review-v1', status: 'prepared',
    startedAt, completedAt: new Date().toISOString(), execution,
    package: { name: metadata.name, version: metadata.version, contractVersion: contract.version, notationProfile: instrument.notationProfile },
    runtime: { node: process.version, mermaid: mermaidPackage.version, core: corePackage.version },
    source: { ...source, unchanged: true, authority: 'content identity; reviewer authority and Git ancestry are separate' },
    themes, caseIds: instrument.cases.map(item => item.id), renders, artifacts,
    totals: { cases: instrument.cases.length, questions: responses.answers.length, svgRenders: renders.length, warnings: 0 },
    evidence: { preparation: 'executed_native_rendering_only', readerObservations: 'none_collected',
      clinicalQualification: 'not_established', deploymentApproval: 'not_granted', patientDataAuthority: 'not_granted' },
  };
  await writeFile(resolve(output, 'receipt.json'), json(receipt), { flag: 'wx' });
  return receipt;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    const [destination = 'artifacts/interpretation-review', ...extra] = process.argv.slice(2);
    if (extra.length) throw new Error('Usage: npm run review:prepare -- [new-output-directory]');
    const receipt = await prepareInterpretationReview(destination);
    console.log(`Prepared ${receipt.totals.cases} original synthetic cases, ${receipt.totals.questions} questions and ${receipt.totals.svgRenders} native SVGs at ${resolve(destination)}`);
  } catch (error) {
    console.error(error instanceof Error ? error.message : 'Interpretation preparation failed');
    process.exitCode = 1;
  }
}
