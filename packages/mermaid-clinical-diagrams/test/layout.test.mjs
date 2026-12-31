import assert from 'node:assert/strict';
import test from 'node:test';
import { layoutPedigree, glyphBoundary, wrapPedigreeText } from '../src/layout.mjs';
import { renderPedigree } from '../src/renderer.mjs';
import { VALID_DOMAIN_CASES } from './domain-cases.mjs';

test('direct JSON rendering applies the same bounded SVG ID and theme contract as the host', () => {
  const document = VALID_DOMAIN_CASES[0].document;
  for (const id of ['', 'bad id', '1initial', 'a:b', 'a'.repeat(129), null]) {
    assert.throws(() => renderPedigree(document, { id }), /SVG id must start with a letter/u);
  }
  assert.throws(() => renderPedigree(document, { theme: 'unsupported' }), /Supported pedigree themes/u);
  assert.match(renderPedigree(document, { id: 'a'.repeat(128) }), /class="rcagent-pedigree"/u);
});

test('invalid canonical documents fail before geometry, with original diagnostic paths', () => {
  assert.throws(() => layoutPedigree({}), error => error.diagnostics.some(item => item.path === '/persons'));
  const document = structuredClone(VALID_DOMAIN_CASES[0].document);
  document.parentages[0].parentId = 'UNDECLARED';
  assert.throws(() => layoutPedigree(document), error => error.diagnostics.some(item => item.path === '/parentages/0/parentId' && item.code === 'UNKNOWN_PERSON'));
});

test('wrapping preserves paragraphs, combining marks, wide Unicode and tab spacing', () => {
  assert.deepEqual(wrapPedigreeText('ab\tcd\ne\u0301界界', 90), ['ab    cd', 'e\u0301界界']);
  assert.deepEqual(wrapPedigreeText('abcdefghij', 36), ['abcd', 'efgh', 'ij']);
  assert.deepEqual(wrapPedigreeText('a\r\nb\rc', 90), ['a', 'b', 'c']);
});

test('glyph boundary geometry independently satisfies each supplied shape equation', () => {
  for (const symbol of ['circle', 'square', 'diamond']) {
    const node = { x: 20, y: 30, symbol };
    const point = glyphBoundary(node, { x: 120, y: 130 });
    const dx = Math.abs(point.x - 20); const dy = Math.abs(point.y - 30);
    const distance = symbol === 'circle' ? Math.hypot(dx, dy) : symbol === 'diamond' ? dx + dy : Math.max(dx, dy);
    assert.ok(Math.abs(distance - 18) < 1e-10);
    assert.throws(() => glyphBoundary(node, { x: 20, y: 30 }), /distinct target/u);
  }
});

test('decoded JSON has a separate explicit rendering resource limit', () => {
  const source = VALID_DOMAIN_CASES[0].document.sources[0];
  const document = { schemaVersion: '0.2.0', kind: 'pedigree', notationProfile: 'nsgc-pedigree-2008-2022-2025corr',
    dataClassification: 'synthetic', id: 'LARGE', title: '[Synthetic resource bound]', sources: [source], unions: [], parentages: [],
    persons: Array.from({ length: 200 }, (_, i) => ({ id: `P${i}`, label: '[Person]', displaySymbol: 'diamond', sourceRefs: ['S1'],
      findings: Array.from({ length: 16 }, (_, j) => ({ id: `F${i}_${j}`, label: 'x'.repeat(512), status: 'unknown', sourceRefs: ['S1'] })) })) };
  assert.throws(() => layoutPedigree(document), /1,048,576 UTF-16 code units/u);
});
