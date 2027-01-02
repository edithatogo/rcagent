import assert from 'node:assert/strict';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { createMermaid } from 'mermaid';
import { parsePedigree, validatePedigree, serializePedigree, deserializePedigree,
  layoutPedigree, renderPedigree, registerClinicalDiagrams, projectPedigreeAnalysisDag } from '../src/index.mjs';
import { E2_SEEDS, E2_TOPOLOGIES, generatedPedigreeSource } from './generated-pedigree-cases.mjs';

const assumptions = { inheritance: 'diploid-autosomal', founders: 'unrelated-noninbred', missingParents: 'unrelated-unobserved' };
const projection = { assumptions, allowLoss: true, hypothesisId: null };
const sorted = values => [...values].sort();
const dom = svg => new JSDOM(svg, { contentType: 'image/svg+xml' }).window.document;
const renamed = (value, names) => typeof value === 'string' ? (names.get(value) ?? value)
  : Array.isArray(value) ? value.map(item => renamed(item, names))
    : value && typeof value === 'object' ? Object.fromEntries(Object.entries(value).map(([key, item]) => [key, renamed(item, names)])) : value;
const geometry = layout => ({
  nodes: layout.nodes.map(({ id, x, y, width, height, box, rank, symbol }) => ({ id, x, y, width, height, box, rank, symbol })),
  parentages: layout.parentages,
  unions: layout.unions,
});

for (const topology of E2_TOPOLOGIES) for (const seed of E2_SEEDS) {
  test(`E2 generated ${topology} seed=${seed}: lossless source, equivariance, geometry and rejection`, () => {
    const source = generatedPedigreeSource(topology, seed);
    const document = parsePedigree(source); const original = structuredClone(document);
    assert.equal(document.persons.length, 16);
    assert.deepEqual(deserializePedigree(serializePedigree(document)), document);
    const comments = source.split('\n').map((line, i) => line ? `  ${line} %% generated comment ${i}` : '').join('\r\n');
    assert.deepEqual(parsePedigree(comments), document);
    // Same-length, order-preserving IDs avoid conflating semantic renaming with
    // changed text measurement. Compare outputs after applying the inverse map.
    const mapping = new Map(document.persons.map(person => [person.id, `Q${person.id.slice(1)}`]));
    const inverse = new Map([...mapping].map(([before, after]) => [after, before]));
    const changed = renamed(document, mapping);
    assert.equal(validatePedigree(changed).valid, true);
    assert.deepEqual(deserializePedigree(serializePedigree(changed)), changed);
    assert.deepEqual(renamed(projectPedigreeAnalysisDag(changed, projection).rows, inverse), projectPedigreeAnalysisDag(document, projection).rows);
    assert.deepEqual(renamed(geometry(layoutPedigree(changed)), inverse), geometry(layoutPedigree(document)));
    const reordered = structuredClone(document); reordered.persons.reverse(); reordered.parentages.reverse();
    assert.equal(validatePedigree(reordered).valid, true);
    assert.deepEqual(projectPedigreeAnalysisDag(reordered, projection).rows, projectPedigreeAnalysisDag(document, projection).rows);
    for (const candidate of [document, changed, reordered]) {
      const layout = layoutPedigree(candidate);
      assert.ok(Number.isFinite(layout.width) && Number.isFinite(layout.height) && layout.width > 0 && layout.height > 0);
      assert.deepEqual(sorted(layout.nodes.map(node => node.id)), sorted(candidate.persons.map(person => person.id)));
      assert.deepEqual(sorted(layout.parentages.map(edge => edge.id)), sorted(candidate.parentages.map(edge => edge.id)));
      for (const node of layout.nodes) {
        assert.ok([node.x, node.y, node.box.x, node.box.y, node.box.width, node.box.height].every(Number.isFinite));
        assert.ok(node.box.x >= 0 && node.box.y >= 0 && node.box.x + node.box.width <= layout.width && node.box.y + node.box.height <= layout.height);
      }
      for (let i = 0; i < layout.nodes.length; i += 1) for (let j = i + 1; j < layout.nodes.length; j += 1) {
        const a = layout.nodes[i].box; const b = layout.nodes[j].box;
        assert.equal(a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height, false, 'person annotation boxes overlap');
      }
      for (const edge of layout.parentages) {
        assert.ok(edge.points.every(point => Number.isFinite(point.x) && Number.isFinite(point.y)));
        const supplied = candidate.parentages.find(item => item.id === edge.id);
        assert.ok(supplied, 'geometry edge must identify a supplied source assertion');
        assert.equal(edge.childId, supplied.childId); assert.equal(edge.parentId, supplied.parentId); assert.equal(edge.kind, supplied.kind);
        const child = layout.nodes.find(node => node.id === supplied.childId); const end = edge.points.at(-1);
        assert.equal(end.x, child.x); assert.equal(end.y, child.y - child.radius);
      }
      const xml = dom(renderPedigree(candidate, { id: `e2-${topology}-${seed}` }));
      assert.deepEqual(JSON.parse(xml.querySelector('.pedigree-source-metadata').textContent).source, candidate);
      assert.deepEqual(sorted([...xml.querySelectorAll('.pedigree-person')].map(node => node.getAttribute('data-id'))), sorted(candidate.persons.map(person => person.id)));
    }
    for (const [alter, code] of [
      [copy => { copy.persons[1].id = copy.persons[0].id; }, 'DUPLICATE_ID'],
      [copy => { copy.parentages[0].parentId = 'UNDECLARED'; }, 'UNKNOWN_PERSON'],
      [copy => { copy.persons[0].sourceRefs = ['UNDECLARED']; }, 'UNKNOWN_SOURCE'],
      [copy => { copy.persons[0].displaySymbol = 'hexagon'; }, 'INVALID_ENUM'],
      [copy => { copy.persons[0].invented = true; }, 'UNKNOWN_FIELD'],
    ]) {
      const invalid = structuredClone(document); alter(invalid);
      const result = validatePedigree(invalid); assert.equal(result.valid, false);
      assert.ok(result.diagnostics.some(item => item.code === code), JSON.stringify(result.diagnostics));
    }
    const edge = document.parentages.find(item => !item.hypothesisId);
    const cyclic = structuredClone(document);
    cyclic.parentages.push({ id: 'CYCLIC', kind: 'genetic', parentId: edge.childId, childId: edge.parentId, certainty: 'reported', sourceRefs: ['S'] });
    assert.ok(validatePedigree(cyclic).diagnostics.some(item => item.code === 'DIRECTED_PARENTAGE_CYCLE'));
    assert.deepEqual(document, original, 'public operations must not mutate the caller source');
  });
  test(`E2 grammar perturbations ${topology} seed=${seed}: bounded explicit rejection`, () => {
    const source = generatedPedigreeSource(topology, seed);
    const variants = [source + 'unsupported_decl X\n', source + 'person\n', source + 'title "unterminated\n',
      source.replace('symbol=square', 'symbol=square symbol=circle'), source.replace('symbol=square', 'symbol='),
      source.replace(' -> ', ' - '), source.replace('pedigree-beta\n', 'pedigree-beta suffix\n'), source + 'person EXTRA "[Extra]" symbol=diamond birthOrder=-1 source=S\n'];
    assert.equal(variants.length, 8);
    for (const candidate of variants) assert.throws(() => parsePedigree(candidate), error => error.name === 'PedigreeSyntaxError' && ['PEDIGREE_SYNTAX', 'PEDIGREE_DOMAIN'].includes(error.code));
    assert.deepEqual(parsePedigree(source), parsePedigree(source), 'failure does not contaminate subsequent parsing');
  });
}

for (const topology of E2_TOPOLOGIES) test(`E2 native public host ${topology}: all explicit identities survive`, async () => {
  const source = generatedPedigreeSource(topology, E2_SEEDS[0]); const original = parsePedigree(source);
  const mermaid = createMermaid(); await registerClinicalDiagrams(mermaid);
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict' });
  const result = await mermaid.render(`e2-native-${topology}`, source);
  const xml = dom(result.svg);
  assert.deepEqual(JSON.parse(xml.querySelector('.pedigree-source-metadata').textContent).source, original);
  assert.deepEqual(sorted([...xml.querySelectorAll('.pedigree-person')].map(node => node.getAttribute('data-id'))), sorted(original.persons.map(person => person.id)));
  assert.equal(xml.querySelectorAll('.pedigree-parentage').length, original.parentages.length);
  assert.equal(xml.documentElement.getAttribute('role'), 'img');
  assert.deepEqual(result.warnings, []);
});
