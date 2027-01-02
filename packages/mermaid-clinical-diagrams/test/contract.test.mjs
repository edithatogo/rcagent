import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { isDeepStrictEqual } from 'node:util';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { createMermaid } from 'mermaid';
import * as api from '@rcagent/mermaid-clinical-diagrams';
import { EXPANDED_DOMAIN_CASES, extendedDocument, extendedPerson, extendedRelation } from './expanded-domain-cases.mjs';

// Independent public-API acceptance. Declarations cannot generate their own
// passing tests or promote a separate clinical or browser qualification.
const root = new URL('../', import.meta.url);
const readJson = path => JSON.parse(readFileSync(new URL(path, root), 'utf8'));
const contract = readJson('contract.json');
const source = readFileSync(new URL('test/fixtures/production-basic.mmd', root), 'utf8');
const basic = () => readJson('test/fixtures/basic.json');
const fixture = id => {
  const found = EXPANDED_DOMAIN_CASES.find(item => item.id === id);
  assert.ok(found, 'Independent fixture missing: ' + id);
  return found.document;
};
const paths = {
  schema_path: 'schema/pedigree.schema.json', validator_path: 'src/pedigree.mjs',
  test_path: 'test/contract.test.mjs', fixture_manifest_path: 'test/fixtures/expectations.json',
  parser_path: 'src/parser.mjs', layout_path: 'src/layout.mjs', renderer_path: 'src/renderer.mjs',
  registration_path: 'src/integration.mjs', interchange_path: 'src/interchange.mjs', admission_path: 'src/admission.mjs',
};
const publicTypes = {
  validatePedigree: 'function', parsePedigree: 'function', PedigreeSyntaxError: 'function',
  layoutPedigree: 'function', renderPedigree: 'function', pedigreeDiagram: 'object',
  createPedigreeDiagram: 'function', registerClinicalDiagrams: 'function',
  assertStandalonePedigreeSource: 'function', assertStandaloneSvg: 'function', renderStandalonePedigree: 'function',
  PedigreeInterchangeError: 'function', serializePedigree: 'function', deserializePedigree: 'function',
  exportPedigree: 'function', importPedigree: 'function',
  assessPedigreeConformance: 'function', projectPedigreeAnalysis: 'function',
  projectPedigreeAnalysisDag: 'function',
  PEDIGREE_NOTATION_PROFILE: 'object',
  PedigreeConformanceError: 'function',
  PEDIGREE_ANALYSIS_PROFILE: 'object',
  PedigreeAnalysisError: 'function',
  projectPedigreeForKinship2: 'function',
  createKinship2Request: 'function',
  acceptKinship2Result: 'function',
  pedigreeInverseLimit: 'function',
  PEDIGREE_INTERCHANGE_PROFILES: 'object',
  getPedigreeInterchangeProfile: 'function',
  exportProfiledPedigree: 'function',
  importProfiledPedigree: 'function',
  reconstructPedigreeFromReceipt: 'function',
  assessGedcomParentageAssertion: 'function',
};
const versions = ['0.1.0', '0.2.0', '0.3.0'];
const boundaries = {
  node: 'dedicated contract suite', browser: 'separate existing hosted qualification',
  standards: 'separate source review', clinical: 'not established by software tests',
};
const gates = ['npm run test:coverage', 'npm run check:types', 'npm run check:implementation', 'npm run render:examples', 'npm run test:browser'];
const assuranceProfiles = [
  { id: 'clinical-pedigree-distribution-v1', contract_path: 'distribution-contract.json',
    test_path: 'test/packaged-consumer.test.mjs', command: 'npm run test:package',
    claim: 'installed tarball qualification; external publication is separately evidenced' },
  { id: 'pedigree-interpretation-review-v1', contract_path: 'qualification/interpretation-contract.json',
    test_path: 'test/interpretation-review.test.mjs', command: 'npm run review:prepare',
    claim: 'synthetic review preparation; no human clinical observations or deployment authority' },
  { id: 'pedigree-source-and-analysis-v2', contract_path: 'qualification/standards-interchange/notation-contract.json',
    test_path: 'test/public-profiles.test.mjs', command: 'npm run test:profiles',
    claim: 'versioned source diagnostics, explicit reduced formats and distinct analytical assumptions; geometry, numerical engine and clinical qualification remain separately evidenced' },
];
const assuranceScripts = {
  'test:package': 'node scripts/verify-package.mjs',
  'review:prepare': 'node scripts/prepare-interpretation-review.mjs',
  'test:profiles': 'node --test test/conformance.test.mjs test/analysis.test.mjs test/analysis-kinship2.test.mjs test/interchange-profiles.test.mjs test/profile-integration-regression.test.mjs test/public-profiles.test.mjs',
};
const trackedFiles = [...Object.values(paths), 'src/index.mjs', 'src/detector.mjs', 'index.d.ts',
  ...assuranceProfiles.flatMap(profile => [profile.contract_path, profile.test_path]),
  'scripts/verify-package.mjs', 'scripts/prepare-interpretation-review.mjs'];
const artifacts = {
  package: readJson('package.json'), lock: readJson('package-lock.json'), schema: readJson(paths.schema_path),
  runtime: { mermaid: readJson('node_modules/mermaid/package.json').version, core: readJson('node_modules/@mermaid-js/core/package.json').version },
  exports: Object.fromEntries(Object.entries(api).map(([name, value]) => [name, typeof value])),
  files: Object.fromEntries(trackedFiles.map(path => {
    let exists = false;
    try { exists = statSync(new URL(path, root)).isFile(); } catch { /* Report the missing target below. */ }
    return [path, exists];
  })),
};
const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const nonempty = value => typeof value === 'string' && value.trim().length > 0;
const sameMembers = (a, b) => Array.isArray(a) && a.length === b.length && isDeepStrictEqual([...a].sort(), [...b].sort());
function requireBinding(condition, code, detail) {
  if (!condition) throw Object.assign(new Error(code + ': ' + detail), { code });
}
const equalBinding = (a, b, code, detail) => requireBinding(isDeepStrictEqual(a, b), code, detail);

// A bounded local guard checks the same registry used to register actual tests.
function checkBindings(c, a = artifacts, handlers = acceptanceHandlers) {
  requireBinding(object(c), 'CONTRACT_SHAPE', 'Expected contract object.');
  const acceptance = c.acceptance;
  requireBinding(object(acceptance) && sameMembers(Object.keys(acceptance),
    ['revision', 'test_path', 'command', 'requirements', 'execution_boundaries', 'required_gates']), 'ACCEPTANCE_SHAPE', 'Acceptance fields changed.');
  equalBinding(acceptance.revision, 2, 'ACCEPTANCE_REVISION', 'Unsupported acceptance revision.');
  equalBinding(acceptance.test_path, paths.test_path, 'ACCEPTANCE_PATH', 'Dedicated suite path changed.');
  equalBinding(acceptance.command, 'npm run test:contracts', 'ACCEPTANCE_COMMAND', 'Dedicated command changed.');
  equalBinding(acceptance.execution_boundaries, boundaries, 'EXECUTION_BOUNDARY', 'Node execution cannot establish other qualifications.');
  requireBinding(sameMembers(acceptance.required_gates, gates), 'REQUIRED_GATES', 'Existing gates remain required.');
  requireBinding(Array.isArray(acceptance.requirements) && acceptance.requirements.length > 0, 'REQUIREMENTS_SHAPE', 'Requirements cannot be empty.');
  const byId = new Map(); const expectedStates = {};
  for (const handler of handlers) {
    requireBinding(nonempty(handler.id) && typeof handler.run === 'function', 'INVALID_HANDLER', 'Callable handler required.');
    requireBinding(!byId.has(handler.id), 'DUPLICATE_HANDLER', handler.id);
    byId.set(handler.id, handler);
    for (const [name, state] of Object.entries(handler.capabilities)) {
      requireBinding(!Object.hasOwn(expectedStates, name), 'DUPLICATE_HANDLER_CAPABILITY', name);
      expectedStates[name] = state;
    }
  }
  const declarations = new Map(); const owners = new Map();
  for (const requirement of acceptance.requirements) {
    requireBinding(object(requirement) && sameMembers(Object.keys(requirement),
      ['id', 'verification_kind', 'capabilities', 'guarantee', 'positive', 'negative']), 'REQUIREMENT_SHAPE', 'Requirement fields changed.');
    requireBinding(nonempty(requirement.id), 'INVALID_REQUIREMENT_ID', 'Empty requirement ID.');
    requireBinding(!declarations.has(requirement.id), 'DUPLICATE_REQUIREMENT', requirement.id);
    declarations.set(requirement.id, requirement);
    requireBinding(['guarantee', 'positive', 'negative'].every(key => nonempty(requirement[key])), 'EMPTY_ACCEPTANCE_TEXT', requirement.id);
    requireBinding(Array.isArray(requirement.capabilities) && requirement.capabilities.length > 0
      && requirement.capabilities.every(nonempty), 'CAPABILITY_BINDING_SHAPE', requirement.id);
  }
  for (const id of declarations.keys()) requireBinding(byId.has(id), 'UNBOUND_REQUIREMENT', id);
  for (const id of byId.keys()) requireBinding(declarations.has(id), 'MISSING_REQUIREMENT', id);
  requireBinding(handlers.length === 15 && Object.keys(expectedStates).length === 21, 'ACCEPTANCE_SCOPE', 'Expected 15 handlers and 21 capability states.');
  for (const requirement of declarations.values()) for (const name of requirement.capabilities) {
    requireBinding(Object.hasOwn(expectedStates, name), 'UNKNOWN_CAPABILITY_BINDING', name);
    requireBinding(!owners.has(name), 'DUPLICATE_CAPABILITY_BINDING', name);
    owners.set(name, requirement.id);
  }
  for (const name of Object.keys(expectedStates)) requireBinding(owners.has(name), 'UNOWNED_CAPABILITY', name);
  for (const requirement of declarations.values()) {
    const handler = byId.get(requirement.id);
    requireBinding(sameMembers(requirement.capabilities, Object.keys(handler.capabilities)), 'WRONG_CAPABILITY_BINDING', requirement.id);
    equalBinding(requirement.verification_kind, handler.kind, 'VERIFICATION_KIND', requirement.id);
  }
  requireBinding(object(c.capabilities), 'CAPABILITIES_SHAPE', 'Expected explicit capability states.');
  for (const name of Object.keys(c.capabilities)) requireBinding(Object.hasOwn(expectedStates, name), 'UNKNOWN_CAPABILITY', name);
  for (const [name, state] of Object.entries(expectedStates)) {
    requireBinding(Object.hasOwn(c.capabilities, name), 'MISSING_CAPABILITY', name);
    equalBinding(c.capabilities[name], state, 'CAPABILITY_STATE', name);
  }
  checkArtifacts(c, a);
}

function checkArtifacts(c, a) {
  equalBinding(c.contract_id, 'clinical-pedigree-contract-v0', 'CONTRACT_ID', 'Contract identity changed.');
  equalBinding(c.version, '0.3.0', 'CONTRACT_VERSION', 'Canonical model version changed.');
  equalBinding(c.implementation_version, '0.4.0', 'IMPLEMENTATION_VERSION', 'Implementation version changed.');
  equalBinding(c.assurance_profiles, assuranceProfiles, 'ASSURANCE_PROFILES', 'Companion assurance contracts and their limits must remain explicit.');
  for (const [name, command] of Object.entries(assuranceScripts))
    equalBinding(a.package.scripts?.[name], command, 'ASSURANCE_COMMAND', 'Companion assurance command changed: ' + name);
  equalBinding([a.package.version, a.lock.version, a.lock.packages?.['']?.version], ['0.4.0', '0.4.0', '0.4.0'], 'PACKAGE_VERSIONS', 'Package and both lock roots must agree.');
  equalBinding(c.supported_schema_versions, versions, 'SUPPORTED_VERSIONS', 'Legacy support changed.');
  equalBinding(a.schema.properties?.schemaVersion?.enum, versions, 'SCHEMA_VERSIONS', 'Schema versions changed.');
  equalBinding(a.schema.$id, 'urn:rcagent:clinical-pedigree:0.3.0', 'SCHEMA_ID', 'Schema identity changed.');
  equalBinding([c.notation_profile?.id, a.schema.properties?.notationProfile?.const],
    ['nsgc-pedigree-2008-2022-2025corr', 'nsgc-pedigree-2008-2022-2025corr'], 'NOTATION_PROFILE', 'Notation profile changed.');
  equalBinding(c.notation_profile.conformance_status, 'independent_source_review_passed_for_declared_profile', 'PROFILE_QUALIFICATION', 'Source review is a separate claim.');
  equalBinding(c.notation_profile.references?.map(ref => ref.doi), ['10.1007/s10897-008-9169-9', '10.1002/jgc4.1621', '10.1002/jgc4.2020'], 'PROFILE_REFERENCES', 'Profile includes the 2025 correction.');
  equalBinding(c.input_format, ['pedigree-beta text', 'canonical JSON', 'explicit PLINK .fam profile', 'Phenopackets v2 Pedigree component'], 'INPUT_PROFILES', 'Input profiles changed.');
  equalBinding(c.runtime, {
    mermaid: '13.0.0', core: '13.0.0', integration: 'native_stateless_DiagramPlugin', output: 'checked_SvgWriter', dom_required: false,
    qualification: 'exact-source native Node/SVG checks plus separately required hosted-browser evidence',
  }, 'RUNTIME_CONTRACT', 'Native stateless Mermaid 13 and separate browser evidence are required.');
  equalBinding(a.runtime, { mermaid: '13.0.0', core: '13.0.0' }, 'INSTALLED_RUNTIME', 'Installed runtime changed.');
  equalBinding(a.package.peerDependencies, { mermaid: '13.0.0', '@mermaid-js/core': '13.0.0' }, 'PEER_RUNTIME', 'Peer runtime changed.');
  equalBinding(a.package.name, '@rcagent/mermaid-clinical-diagrams', 'PACKAGE_ID', 'Public package identity changed.');
  equalBinding(a.package.private, true, 'RELEASE_BOUNDARY', 'This package remains guarded against npm registry publication; release records are external evidence.');
  equalBinding(a.package.exports, { '.': { types: './index.d.ts', import: './src/index.mjs' }, './package.json': './package.json' }, 'PUBLIC_ENTRY', 'Public entry changed.');
  equalBinding(a.exports, publicTypes, 'PUBLIC_EXPORTS', 'Accepted public names and types changed.');
  equalBinding(a.package.mermaid, { plugin: 'diagram', id: 'rcagent-pedigree', formats: ['svg'], detector: './src/detector.mjs', entry: './src/integration.mjs', export: 'pedigreeDiagram' }, 'PLUGIN_MANIFEST', 'Native manifest changed.');
  equalBinding(a.package.scripts?.['test:contracts'], 'node --test test/contract.test.mjs', 'CONTRACT_SCRIPT', 'Advertised command must execute this suite.');
  for (const name of ['test', 'test:coverage']) requireBinding(a.package.scripts?.[name]?.includes('test/*.test.mjs') === true, 'NORMAL_SUITE_BINDING', name);
  for (const command of gates) requireBinding(nonempty(a.package.scripts?.[command.slice(8)]), 'GATE_SCRIPT', command);
  for (const [field, path] of Object.entries(paths)) equalBinding(c[field], path, 'CONTRACT_PATH', field);
  for (const path of trackedFiles) requireBinding(a.files[path] === true, 'MISSING_CONTRACT_FILE', path);
}

async function declarationAcceptance(t) {
  checkBindings(contract);
  const cases = [
    ['missing acceptance', 'ACCEPTANCE_SHAPE', c => { delete c.acceptance; }],
    ['empty requirements', 'REQUIREMENTS_SHAPE', c => { c.acceptance.requirements = []; }],
    ['missing requirement', 'MISSING_REQUIREMENT', c => { c.acceptance.requirements.pop(); }],
    ['duplicate requirement', 'DUPLICATE_REQUIREMENT', c => { c.acceptance.requirements.push(structuredClone(c.acceptance.requirements[0])); }],
    ['unbound requirement', 'UNBOUND_REQUIREMENT', c => { c.acceptance.requirements.push({ ...c.acceptance.requirements[0], id: 'PED-UNBOUND-001' }); }],
    ['empty acceptance oracle', 'EMPTY_ACCEPTANCE_TEXT', c => { c.acceptance.requirements[0].positive = ''; }],
    ['missing capability owner', 'UNOWNED_CAPABILITY', c => { c.acceptance.requirements.find(r => r.id === 'PED-MODEL-001').capabilities.pop(); }],
    ['duplicate capability owner', 'DUPLICATE_CAPABILITY_BINDING', c => { c.acceptance.requirements[0].capabilities.push('layout'); }],
    ['unknown capability binding', 'UNKNOWN_CAPABILITY_BINDING', c => { c.acceptance.requirements[0].capabilities.push('risk_calculation'); }],
    ['wrong capability owner', 'WRONG_CAPABILITY_BINDING', c => {
      const first = c.acceptance.requirements.find(r => r.id === 'PED-LAYOUT-001');
      const second = c.acceptance.requirements.find(r => r.id === 'PED-GRAMMAR-001');
      [first.capabilities, second.capabilities] = [second.capabilities, first.capabilities];
    }],
    ['declaration promoted to behavioral proof', 'VERIFICATION_KIND', c => { c.acceptance.requirements[0].verification_kind = 'behavior'; }],
    ['missing capability', 'MISSING_CAPABILITY', c => { delete c.capabilities.layout; }],
    ['unknown capability', 'UNKNOWN_CAPABILITY', c => { c.capabilities.kinship = 'implemented'; }],
    ...['clinical_calculation', 'clinical_qualification', 'release', 'actual_clinical_data_use', 'standards_profile_qualification'].map(name =>
      ['unsupported state: ' + name, 'CAPABILITY_STATE', c => { c.capabilities[name] = 'qualified'; }]),
    ['canonical version drift', 'CONTRACT_VERSION', c => { c.version = '0.4.0'; }],
    ['implementation version drift', 'IMPLEMENTATION_VERSION', c => { c.implementation_version = '0.3.0'; }],
    ['missing companion contract', 'ASSURANCE_PROFILES', c => { c.assurance_profiles.pop(); }],
    ['review preparation promoted to clinical proof', 'ASSURANCE_PROFILES', c => { c.assurance_profiles[1].claim = 'clinical validation established'; }],
    ['dropped legacy support', 'SUPPORTED_VERSIONS', c => { c.supported_schema_versions.shift(); }],
    ['unsupported input profile', 'INPUT_PROFILES', c => { c.input_format.push('full PLINK PED/MAP'); }],
    ['mutable v12 declaration', 'RUNTIME_CONTRACT', c => { c.runtime.integration = 'mutable_v12_db'; }],
    ...['browser', 'standards', 'clinical'].map(name => ['Node claims ' + name + ' qualification', 'EXECUTION_BOUNDARY', c => { c.acceptance.execution_boundaries[name] = 'established by Node tests'; }]),
    ['dropped browser gate', 'REQUIRED_GATES', c => { c.acceptance.required_gates.pop(); }],
    ['wrong acceptance path', 'ACCEPTANCE_PATH', c => { c.acceptance.test_path = 'test/pedigree.test.mjs'; }],
    ['out-of-package module path', 'CONTRACT_PATH', c => { c.renderer_path = '../renderer.mjs'; }],
    ['wrong fixture path', 'CONTRACT_PATH', c => { c.fixture_manifest_path = 'test/fixtures/basic.json'; }],
  ];
  for (const [name, code, change] of cases) await t.test('rejects ' + name, () => {
    const changed = structuredClone(contract); change(changed);
    assert.throws(() => checkBindings(changed), error => error.code === code);
  });
  for (const [name, code, change] of [
    ['missing export', 'PUBLIC_EXPORTS', a => { delete a.exports.renderPedigree; }],
    ['unaccepted export', 'PUBLIC_EXPORTS', a => { a.exports.calculateRisk = 'function'; }],
    ['wrong public entry', 'PUBLIC_ENTRY', a => { a.package.exports['.'].import = './src/private.mjs'; }],
    ['lockfile root drift', 'PACKAGE_VERSIONS', a => { a.lock.version = '0.3.0'; }],
    ['lockfile package drift', 'PACKAGE_VERSIONS', a => { a.lock.packages[''].version = '0.3.0'; }],
    ['unimplemented schema version', 'SCHEMA_VERSIONS', a => { a.schema.properties.schemaVersion.enum.push('0.4.0'); }],
    ['runtime mismatch', 'INSTALLED_RUNTIME', a => { a.runtime.mermaid = '12.0.0'; }],
    ['npm publication guard removed', 'RELEASE_BOUNDARY', a => { a.package.private = false; }],
    ['missing module file', 'MISSING_CONTRACT_FILE', a => { a.files[paths.renderer_path] = false; }],
    ['missing dedicated test file', 'MISSING_CONTRACT_FILE', a => { a.files[paths.test_path] = false; }],
    ['nonexecuting command', 'CONTRACT_SCRIPT', a => { a.package.scripts['test:contracts'] = 'node --version'; }],
    ['nonexecuting distribution command', 'ASSURANCE_COMMAND', a => { a.package.scripts['test:package'] = 'node --version'; }],
    ['missing companion contract file', 'MISSING_CONTRACT_FILE', a => { a.files['distribution-contract.json'] = false; }],
  ]) await t.test('rejects ' + name, () => {
    const changed = structuredClone(artifacts); change(changed);
    assert.throws(() => checkBindings(contract, changed), error => error.code === code);
  });
  for (const [name, code, handlers] of [
    ['duplicate handler', 'DUPLICATE_HANDLER', [...acceptanceHandlers, acceptanceHandlers[0]]],
    ['absent handler', 'UNBOUND_REQUIREMENT', acceptanceHandlers.slice(1)],
    ['orphan handler', 'MISSING_REQUIREMENT', [...acceptanceHandlers, { id: 'PED-ORPHAN-001', capabilities: {}, run() {} }]],
    ['noncallable handler', 'INVALID_HANDLER', acceptanceHandlers.map((handler, index) => index ? handler : { ...handler, run: null })],
  ]) await t.test('rejects ' + name, () => assert.throws(() => checkBindings(contract, artifacts, handlers), error => error.code === code));
}

const hasDiagnostic = (error, code, path) => error?.diagnostics?.some(item => item.code === code && (path === undefined || item.path === path)) === true;
function rejects(document, code, path) {
  const result = api.validatePedigree(document);
  assert.equal(result.valid, false);
  assert.ok(hasDiagnostic(result, code, path), JSON.stringify(result.diagnostics));
}
function inspectSvg(svg, inspect) {
  const dom = new JSDOM(svg, { contentType: 'image/svg+xml' });
  try { return inspect(dom.window.document.documentElement); } finally { dom.window.close(); }
}
const withSvg = (document, inspect, options = {}) => inspectSvg(api.renderPedigree(document, options), inspect);
const metadata = svg => JSON.parse(svg.querySelector('desc.pedigree-source-metadata').textContent);
const ids = (svg, selector) => [...svg.querySelectorAll(selector)].map(node => node.getAttribute('data-id'));
const element = (svg, selector, id) => {
  const found = [...svg.querySelectorAll(selector)].find(node => node.getAttribute('data-id') === id);
  assert.ok(found, 'Rendered record missing: ' + id); return found;
};

function modelAcceptance() {
  for (const [file, valid, diagnostic] of [
    ['basic.json', true], ['directed-cycle.json', false, ['DIRECTED_PARENTAGE_CYCLE', '/parentages']],
    ['unknown-reference.json', false, ['UNKNOWN_PERSON', '/parentages/0/parentId']],
  ]) {
    const document = readJson('test/fixtures/' + file); const before = structuredClone(document);
    const result = api.validatePedigree(document);
    assert.equal(result.valid, valid); if (diagnostic) assert.ok(hasDiagnostic(result, ...diagnostic));
    assert.deepEqual(document, before); assert.equal(document.dataClassification, 'synthetic');
  }
  for (const schemaVersion of versions) {
    const document = basic(); document.schemaVersion = schemaVersion;
    assert.deepEqual(api.validatePedigree(document), { valid: true, diagnostics: [] });
    if (schemaVersion !== '0.3.0') {
      document.persons[0].evaluated = { status: 'evaluated', sourceRefs: ['S1'] };
      rejects(document, 'UNSUPPORTED_IN_VERSION', '/persons/0/evaluated');
    }
  }
  const oversized = extendedDocument('BOUND', Array.from({ length: 201 }, (_, i) => extendedPerson('P' + i)));
  rejects(oversized, 'ARRAY_SIZE', '/persons');
}
function grammarAcceptance() {
  const document = api.parsePedigree(source);
  assert.equal(document.schemaVersion, '0.3.0'); assert.equal(document.id, 'FAMILY_DEMO');
  assert.deepEqual(document.persons.map(person => [person.id, person.displaySymbol]), [['A', 'square'], ['B', 'circle'], ['C', 'diamond'], ['D', 'circle']]);
  assert.deepEqual(document.parentages.map(edge => [edge.parentId, edge.childId, edge.unionId]), [['A', 'C', 'U'], ['B', 'C', 'U'], ['A', 'D', 'U'], ['B', 'D', 'U']]);
  assert.deepEqual(document.persons[2].gender, { status: 'unknown', sourceRefs: ['S1'] });
  assert.deepEqual(document.persons[2].sexAssignedAtBirth, { status: 'not-recorded', sourceRefs: ['S1'] });
  assert.throws(() => api.parsePedigree(source + '\nunsupported declaration'), error => error instanceof api.PedigreeSyntaxError && error.code === 'PEDIGREE_SYNTAX' && error.line > 0);
}
function layoutAcceptance() {
  const document = api.parsePedigree(source); const before = structuredClone(document); const layout = api.layoutPedigree(document);
  assert.deepEqual(layout.nodes.map(node => node.id).sort(), ['A', 'B', 'C', 'D']);
  assert.deepEqual(layout.parentages.map(edge => edge.id).sort(), ['AC', 'AD', 'BC', 'BD']);
  const node = id => layout.nodes.find(item => item.id === id);
  assert.ok(node('A').y < node('C').y && node('B').y < node('D').y && node('C').x < node('D').x);
  for (const person of layout.nodes) for (const value of [person.x, person.y, person.box.x, person.box.y, person.box.width, person.box.height]) assert.ok(Number.isFinite(value));
  assert.deepEqual(document, before);
  const invalid = basic(); invalid.parentages[0].parentId = 'MISSING';
  assert.throws(() => api.layoutPedigree(invalid), error => hasDiagnostic(error, 'UNKNOWN_PERSON', '/parentages/0/parentId'));
}
function svgAcceptance() {
  const document = api.parsePedigree(source);
  for (const theme of ['default', 'dark']) withSvg(document, svg => {
    assert.equal(svg.getAttribute('role'), 'img');
    assert.equal(svg.querySelector('title').textContent, 'Two-generation synthetic family');
    const retained = metadata(svg);
    assert.equal(retained.renderer, 'rcagent-pedigree'); assert.equal(retained.version, artifacts.package.version);
    assert.equal(retained.clinicalQualification, 'not-established');
    assert.equal(retained.conformance, 'documented-source-profile');
    assert.equal(retained.source.schemaVersion, '0.3.0'); assert.deepEqual(retained.source, document);
    const reading = svg.querySelector('.pedigree-reading-alternative').textContent;
    for (const supplied of ['unknown', 'not-recorded', 'Condition A', 'S1', 'S2']) assert.ok(reading.includes(supplied), supplied);
  }, { theme });
  api.assertStandaloneSvg(api.renderPedigree(document));
  assert.throws(() => api.renderPedigree(document, { theme: 'unsupported' }), /Supported pedigree themes/u);
  const invalid = basic(); invalid.persons[0].displaySymbol = 'triangle';
  assert.throws(() => api.renderPedigree(invalid), error => hasDiagnostic(error, 'INVALID_ENUM', '/persons/0/displaySymbol'));
}
async function nativeAcceptance() {
  const plugin = api.createPedigreeDiagram();
  assert.equal(plugin.kind, 'diagram'); assert.equal(Object.hasOwn(plugin, 'db'), false);
  assert.notStrictEqual(plugin.parse(source).model, plugin.parse(source).model);
  assert.equal(api.pedigreeDiagram.detector('pedigree-betax\n'), false);
  const host = createMermaid(); await api.registerClinicalDiagrams(host);
  host.initialize({ startOnLoad: false, securityLevel: 'strict', theme: 'default' });
  assert.equal(host.detectType(source), 'rcagent-pedigree');
  const secondSource = source.replace('proband C', 'proband A');
  const first = await host.prepare(source); const second = await host.prepare(secondSource);
  assert.notStrictEqual(first.parse.model, second.parse.model);
  assert.deepEqual([first.parse.model.probandId, second.parse.model.probandId], ['C', 'A']);
  const rendered = await api.renderStandalonePedigree(host, 'contract-native', source);
  assert.equal(rendered.diagramType, 'rcagent-pedigree'); assert.deepEqual(rendered.warnings, []);
  inspectSvg(rendered.svg, svg => assert.deepEqual(metadata(svg).source, api.parsePedigree(source)));
  const invalid = source + '\nparent LOOP C -> A certainty=reported source=S1';
  assert.equal(await host.parse(invalid, { suppressErrors: true }), false);
  await assert.rejects(() => host.render('contract-invalid', invalid));
  const recovered = await api.renderStandalonePedigree(host, 'contract-recovered', secondSource, 'dark');
  inspectSvg(recovered.svg, svg => assert.deepEqual(metadata(svg).source, second.parse.model));
  assert.equal(first.parse.model.probandId, 'C'); api.assertStandalonePedigreeSource(source);
}
function birthAcceptance() {
  const document = fixture('multiple-births'); const layout = api.layoutPedigree(document);
  assert.deepEqual(layout.multipleBirths.map(group => [group.id, group.connectors.length]), [['MONO', 1], ['DI', 0], ['UNKNOWN', 0], ['MIXED', 1]]);
  assert.deepEqual(layout.multipleBirths.find(group => group.id === 'MIXED').connectors[0].memberIds, ['T1', 'T3']);
  withSvg(document, svg => {
    for (const id of ['MONO', 'MIXED']) assert.ok(element(svg, '.pedigree-multiple-birth', id).querySelector('.pedigree-monozygotic-connector'));
    for (const id of ['DI', 'UNKNOWN']) assert.equal(element(svg, '.pedigree-multiple-birth', id).querySelector('.pedigree-monozygotic-connector'), null);
  });
  const invalid = structuredClone(document); invalid.multipleBirths[3].monozygoticSubgroups[0] = ['T1', 'M1'];
  rejects(invalid, 'INVALID_MONOZYGOTIC_SUBGROUP', '/multipleBirths/3/monozygoticSubgroups/0');
}
function parentageAcceptance() {
  withSvg(fixture('adoption-and-fostering'), svg => {
    assert.equal(element(svg, '.pedigree-person', 'CHILD').querySelectorAll('.pedigree-adoption-bracket').length, 2);
    assert.equal(element(svg, '.pedigree-person', 'FOSTERED').querySelector('.pedigree-adoption-bracket'), null);
    const dash = id => element(svg, '.pedigree-parentage', id).querySelector('.pedigree-parentage-line').getAttribute('stroke-dasharray');
    assert.deepEqual(['G1C', 'A1C', 'F1C', 'S1C'].map(dash), [null, '6 4', '2 4', '8 3 2 3']);
  });
  const document = fixture('assisted-reproduction');
  withSvg(document, svg => {
    assert.equal(element(svg, '.pedigree-person', 'SPERM').querySelector('.pedigree-reproductive-role').textContent, 'D');
    assert.equal(element(svg, '.pedigree-person', 'CARRIER').querySelector('.pedigree-reproductive-role').textContent, 'G');
    assert.equal(element(svg, '.pedigree-person', 'INTENDED').querySelector('.pedigree-reproductive-role'), null);
    assert.equal(svg.querySelector('.pedigree-union'), null);
    assert.deepEqual(ids(svg, '.pedigree-parentage'), ['SPERM_CHILD', 'OOCYTE_CHILD', 'GESTATION', 'INTENTION']);
  });
  const invalid = structuredClone(document); invalid.parentages[0].parentId = 'MISSING';
  rejects(invalid, 'UNKNOWN_PERSON', '/parentages/0/parentId');
}
function pregnancyAcceptance() {
  const document = fixture('pregnancy-outcomes');
  withSvg(document, svg => {
    const person = id => element(svg, '.pedigree-person', id);
    assert.equal(person('OUTCOME3').querySelector('.pedigree-glyph').localName, 'polygon');
    assert.equal(person('OUTCOME3').querySelector('.pedigree-pregnancy-loss-slash, .pedigree-deceased'), null);
    for (const id of ['OUTCOME4', 'OUTCOME5']) assert.equal(person(id).querySelectorAll('.pedigree-pregnancy-loss-slash').length, 1);
    assert.equal(person('OUTCOME5').querySelector('.pedigree-deceased'), null); assert.ok(person('OUTCOME5').textContent.includes('ECT'));
  });
  const invalid = structuredClone(document); invalid.persons[0].reproductiveOutcome.status = 'unsupported';
  rejects(invalid, 'INVALID_ENUM', '/persons/0/reproductiveOutcome/status');
}
function findingsAcceptance() {
  const document = fixture('multiple-conditions');
  withSvg(document, svg => {
    for (const person of svg.querySelectorAll('.pedigree-person')) assert.deepEqual(ids(person, '.pedigree-condition'), ['C1', 'C2', 'C3', 'C4']);
    const reading = svg.querySelector('.pedigree-reading-alternative').textContent;
    for (const supplied of ['SYNTHETIC1', 'c.1A>G', 'heterozygous', '[Supplied interpretation]']) assert.ok(reading.includes(supplied), supplied);
    assert.deepEqual(metadata(svg).source, document);
  });
  const fifth = structuredClone(document); fifth.conditions.push({ id: 'C5', label: '[Fifth condition]', sourceRefs: ['S'] }); fifth.shadingConditions.push('C5');
  rejects(fifth, 'ARRAY_SIZE', '/shadingConditions');
  const unknown = structuredClone(document); unknown.shadingConditions[0] = 'MISSING'; rejects(unknown, 'UNKNOWN_CONDITION', '/shadingConditions/0');
}
function historyAcceptance() {
  const document = fixture('relationship-history');
  withSvg(document, svg => {
    const reading = svg.querySelector('.pedigree-reading-alternative').textContent;
    for (const supplied of ['2000-02-29', 'approximate 19.5 years at 2019', '2010', '2018', 'EP']) assert.ok(reading.includes(supplied), supplied);
    assert.deepEqual(metadata(svg).source, document);
  });
  for (const status of ['unknown', 'not-recorded']) {
    const age = { status, sourceRefs: ['S'], asOf: { status: 'reported', value: '2001-02-03', sourceRefs: ['DATE'] } };
    const missingAge = extendedDocument('ASSESSMENT', [extendedPerson('P', 'diamond', { age, reproductiveOutcome: { status: 'ongoing', gestationalAge: age, sourceRefs: ['S'] } })]);
    missingAge.sources.push({ id: 'DATE', label: '[Synthetic assessment date]', kind: 'synthetic-fixture' });
    withSvg(missingAge, svg => {
      const rows = [...svg.querySelector('.pedigree-reading-alternative').querySelectorAll('text')].map(node => node.textContent);
      for (const prefix of ['P age:', 'P gestational age:']) {
        const row = rows.find(value => value.startsWith(prefix)); assert.ok(row, prefix);
        for (const supplied of [status, '2001-02-03', 'sources S', 'as-of sources DATE']) assert.ok(row.includes(supplied), supplied);
      }
    });
  }
  const impossible = structuredClone(document); impossible.persons[0].birthDate.value = '2001-02-29'; rejects(impossible, 'INVALID_DATE', '/persons/0/birthDate/value');
  const reversed = structuredClone(document); reversed.unions[0].episodes[0].end.value = '2009';
  rejects(reversed, 'DATE_ORDER_CONFLICT', '/unions/0/episodes/0/end');
}
function hypothesesAcceptance() {
  const document = fixture('alternative-parentage'); assert.equal(new Set(api.layoutPedigree(document).nodes.map(node => node.rank)).size, 1);
  withSvg(document, svg => {
    for (const [id, hypothesis, marker] of [['AB', 'H1', '?1'], ['BA', 'H2', '?2']]) {
      assert.equal([...element(svg, '.pedigree-parentage', id).querySelectorAll('text')].map(node => node.textContent).join(' '), marker);
      assert.ok(svg.querySelector('.pedigree-header').textContent.includes('Candidate ' + marker + ' = ' + hypothesis));
    }
  });
  const unknown = structuredClone(document); unknown.parentages[0].hypothesisId = 'MISSING'; rejects(unknown, 'UNKNOWN_HYPOTHESIS', '/parentages/0/hypothesisId');
  const cyclic = structuredClone(document); cyclic.parentages[1].hypothesisId = 'H1'; rejects(cyclic, 'DIRECTED_PARENTAGE_CYCLE', '/parentageHypotheses/0');
}
function jsonAcceptance() {
  const document = fixture('multiple-conditions'); const before = structuredClone(document);
  assert.deepEqual(api.deserializePedigree(api.serializePedigree(document)), document); assert.deepEqual(document, before);
  assert.throws(() => api.deserializePedigree('{'), api.PedigreeInterchangeError);
  assert.throws(() => api.deserializePedigree(' '.repeat(1_048_577)), /UTF-8 text/u);
  const oversized = extendedDocument('UNICODE', Array.from({ length: 160 }, (_, i) => extendedPerson('P' + i, 'diamond', {
    label: '中'.repeat(512), findings: Array.from({ length: 4 }, (_, j) => ({ id: 'F' + i + '_' + j, label: '文'.repeat(512), status: 'unknown', sourceRefs: ['S'] })),
  })));
  assert.equal(api.validatePedigree(oversized).valid, true);
  assert.ok(JSON.stringify(oversized).length < 1_048_576 && Buffer.byteLength(JSON.stringify(oversized), 'utf8') > 1_048_576);
  assert.throws(() => api.serializePedigree(oversized), /byte interchange limit/u);
}
function reducedAcceptance() {
  const document = extendedDocument('FAMILY', [extendedPerson('P1', 'circle'), extendedPerson('P2', 'square'), extendedPerson('CHILD')], {
    parentages: [extendedRelation('PATERNAL', 'P1', 'CHILD', { role: 'paternal' }), extendedRelation('MATERNAL', 'P2', 'CHILD', { role: 'maternal' })],
  });
  const rows = text => text.trim().split('\n').map(line => line.split(/\s+/u));
  for (const format of ['plink-fam', 'phenopackets-v2']) {
    const options = { format, sexByPerson: { P1: 'male', P2: 'female', CHILD: 'other' } };
    const result = api.exportPedigree(document, { ...options, allowLoss: true }); assert.equal(result.lossless, false);
    if (format === 'plink-fam') assert.deepEqual(rows(result.data), [
      ['FAMILY', 'P1', '0', '0', '1', '0'], ['FAMILY', 'P2', '0', '0', '2', '0'], ['FAMILY', 'CHILD', 'P1', 'P2', '0', '0'],
    ]);
    else {
      assert.deepEqual(result.data.persons.map(person => person.sex), ['MALE', 'FEMALE', 'OTHER_SEX']);
      assert.deepEqual([result.data.persons[2].paternalId, result.data.persons[2].maternalId], ['P1', 'P2']);
    }
    const imported = api.importPedigree(result.data, { format, dataClassification: 'synthetic' });
    assert.deepEqual(Object.values(imported.mappings.externalIds), ['P1', 'P2', 'CHILD']);
    assert.deepEqual(imported.document.persons.map(person => person.displaySymbol), ['diamond', 'diamond', 'diamond']);
    assert.throws(() => api.exportPedigree(document, options), error => error instanceof api.PedigreeInterchangeError && isDeepStrictEqual(error.diagnostics, result.losses));
    assert.throws(() => api.exportPedigree(document, { ...options, allowLoss: true, parentSlots: { CHILD: { paternal: 'P2', maternal: 'P1' } } }), error => hasDiagnostic(error, 'CONFLICTING_PARENT_ROLE'));
    const absent = extendedDocument('EMPTY', [extendedPerson('P')]);
    const empty = structuredClone(absent); empty.conditions = []; empty.persons[0].findings = [];
    const absentLosses = api.exportPedigree(absent, { format, allowLoss: true }).losses;
    const losses = api.exportPedigree(empty, { format, allowLoss: true }).losses;
    for (const path of ['/unions', '/parentages', '/conditions', '/persons/0/findings']) {
      assert.deepEqual(losses.filter(loss => loss.path === path).map(({ code, path }) => ({ code, path })), [{ code: 'FIELD_NOT_REPRESENTED', path }]);
    }
    for (const path of ['/conditions', '/persons/0/findings']) assert.equal(absentLosses.some(loss => loss.path === path || loss.path.startsWith(path + '/')), false);
  }
}
function admissionAcceptance() {
  // Synthetic placeholders labelled clinical solely to test host admission.
  const document = extendedDocument('ADMISSION', [extendedPerson('P')], { dataClassification: 'clinical', sources: [{ id: 'S', kind: 'supplied-record', label: '[Synthetic admission test]' }] });
  const before = structuredClone(document);
  const result = api.validatePedigree(document); assert.equal(result.valid, false); assert.ok(hasDiagnostic(result, 'CLINICAL_ADMISSION_REQUIRED'));
  const admission = { authority: '[Synthetic test authority]', purpose: '[Contract test]', authorize(copy, context) {
    assert.notStrictEqual(copy, document); assert.ok(Object.isFrozen(copy) && Object.isFrozen(copy.persons[0]) && Object.isFrozen(context));
    return true;
  } };
  assert.deepEqual(api.validatePedigree(document, { admission }), { valid: true, diagnostics: [] });
  withSvg(document, svg => assert.deepEqual(metadata(svg).source, document), { admission });
  const clinicalSource = 'pedigree-beta\ndata clinical\nsource S "[Synthetic admission test]"\nperson P "[Person P]" symbol=diamond source=S\n';
  const parseOnly = { ...admission, authorize: (_copy, context) => context.operation === 'parse' };
  const parsed = api.parsePedigree(clinicalSource, { admission: parseOnly }); assert.equal(parsed.dataClassification, 'clinical');
  assert.throws(() => api.renderPedigree(parsed, { admission: parseOnly }), error => hasDiagnostic(error, 'CLINICAL_ADMISSION_DENIED'));
  assert.throws(() => api.exportPedigree(parsed, { format: 'plink-fam', allowLoss: true, admission: parseOnly }), error => hasDiagnostic(error, 'CLINICAL_ADMISSION_DENIED'));
  for (const returned of [false, 1, 'true', Promise.resolve(true)]) {
    const denied = api.validatePedigree(document, { admission: { ...admission, authorize: () => returned } });
    assert.equal(denied.valid, false); assert.ok(hasDiagnostic(denied, 'CLINICAL_ADMISSION_DENIED'));
  }
  assert.deepEqual(document, before);
}

const acceptanceHandlers = [
  { id: 'PED-CONTRACT-001', kind: 'declaration_guard', capabilities: {
    clinical_calculation: 'not_implemented', clinical_qualification: 'not_qualified', release: 'not_published_to_npm',
    actual_clinical_data_use: 'not_authorised_by_software', standards_profile_qualification: 'independent_agent_source_review_passed',
  }, run: declarationAcceptance },
  { id: 'PED-MODEL-001', kind: 'behavior', capabilities: { bounded_domain_validation: 'implemented', synthetic_fixtures: 'implemented' }, run: modelAcceptance },
  { id: 'PED-GRAMMAR-001', kind: 'behavior', capabilities: { mermaid_text_grammar: 'implemented' }, run: grammarAcceptance },
  { id: 'PED-LAYOUT-001', kind: 'behavior', capabilities: { layout: 'implemented' }, run: layoutAcceptance },
  { id: 'PED-SVG-001', kind: 'behavior', capabilities: { renderer: 'implemented', accessible_reading_alternative: 'implemented' }, run: svgAcceptance },
  { id: 'PED-NATIVE-001', kind: 'behavior', capabilities: { mermaid_registration: 'implemented' }, run: nativeAcceptance },
  { id: 'PED-BIRTH-001', kind: 'behavior', capabilities: { multiple_births: 'implemented' }, run: birthAcceptance },
  { id: 'PED-PARENTAGE-001', kind: 'behavior', capabilities: { typed_social_and_reproductive_relationships: 'implemented' }, run: parentageAcceptance },
  { id: 'PED-PREGNANCY-001', kind: 'behavior', capabilities: { pregnancy_outcomes: 'implemented' }, run: pregnancyAcceptance },
  { id: 'PED-FINDINGS-001', kind: 'behavior', capabilities: { condition_partitions_and_molecular_annotations: 'implemented' }, run: findingsAcceptance },
  { id: 'PED-HISTORY-001', kind: 'behavior', capabilities: { dates_ages_and_relationship_episodes: 'implemented' }, run: historyAcceptance },
  { id: 'PED-HYPOTHESES-001', kind: 'behavior', capabilities: { alternative_parentage_hypotheses: 'implemented' }, run: hypothesesAcceptance },
  { id: 'PED-JSON-001', kind: 'behavior', capabilities: { canonical_json_roundtrip: 'implemented' }, run: jsonAcceptance },
  { id: 'PED-REDUCED-001', kind: 'behavior', capabilities: { reduced_interchange_with_explicit_loss_report: 'implemented' }, run: reducedAcceptance },
  { id: 'PED-ADMISSION-001', kind: 'behavior', capabilities: { clinical_host_admission_interface: 'implemented_default_denied' }, run: admissionAcceptance },
];

// Register the independent registry, never the editable declaration list. Node
// awaits native integration and declaration-drift subtests without silent skips.
for (const handler of acceptanceHandlers) test(handler.id + ': ' + handler.run.name, handler.run);
