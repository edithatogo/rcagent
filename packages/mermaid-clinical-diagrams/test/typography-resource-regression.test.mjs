import assert from 'node:assert/strict';
import test from 'node:test';
import { wrapPedigreeText } from '../src/layout.mjs';

const typography = width => ({ font: { family: 'synthetic', size: 14, weight: 400 },
  ascent: 14, descent: 6, lineHeight: 20,
  measurer: { id: 'literal-boundary-oracle', width,
    metrics: () => ({ ascent: 14, descent: 6, lineHeight: 20 }) } });

test('native wrapping keeps literal ASCII spaces and line normalization', () => {
  const supplied = typography(text => text.length * 10);
  assert.deepEqual(wrapPedigreeText('AB CD EFGH', 40, supplied), ['AB ', 'CD ', 'EFGH']);
  assert.deepEqual(wrapPedigreeText('A\tB\r\n\rC', 100, supplied), ['A    B', '', 'C']);
});

test('native wrapping retains Unicode clusters and controls between ASCII words', () => {
  const family = '👨‍👩‍👧‍👦'; const accent = 'e\u0301';
  const supplied = typography(text => text.replaceAll(family, 'F').replaceAll(accent, 'E').length * 10);
  assert.deepEqual(wrapPedigreeText(`AB ${family}${accent} CD`, 40, supplied), ['AB ', `${family}${accent} `, 'CD']);
  assert.deepEqual(wrapPedigreeText(`${accent}${family}`, 10, supplied), [accent, family]);
  assert.deepEqual(wrapPedigreeText('A\u0001B\u007fC', 20, supplied), ['A\u0001', 'B\u007f', 'C']);
});

test('native ASCII wrapping still checks every prefix for a nonmonotone supplied measurer', () => {
  const supplied = typography(text => text === 'AB' ? 50 : text === 'ABC' ? 15 : text.length * 10);
  assert.deepEqual(wrapPedigreeText('ABC', 20, supplied), ['A', 'BC']);
});

test('native wrapping preserves malformed and oversized width rejection', () => {
  for (const result of [-1, NaN, Infinity]) {
    assert.throws(() => wrapPedigreeText('AB', 40, typography(() => result)), /Invalid native pedigree text width/u);
  }
  assert.throws(() => wrapPedigreeText('A', 40, typography(() => 41)), /grapheme exceeds its text box/u);
});

test('native wrapping preserves callback order across the ASCII and Unicode boundary', () => {
  const accent = 'e\u0301';
  const calls = [];
  const supplied = typography((text, font, style) => {
    calls.push([text, font.family, font.size, font.weight, style]);
    return text.replaceAll(accent, 'E').length * 10;
  });
  assert.deepEqual(wrapPedigreeText(`A ${accent}`, 20, supplied), ['A ', accent]);
  const measuredTexts = ['A', 'A', 'A', 'A', 'A ', ' ', accent, `A ${accent}`, accent, accent];
  assert.deepEqual(calls, measuredTexts.flatMap(text => [
    [text, 'synthetic', 14, 400, 0], [text, 'synthetic', 14, 700, 1],
  ]));
});

test('native wrapping retains the paired callback and rejects a late invalid Unicode width', () => {
  const accent = 'e\u0301';
  const calls = [];
  let accentRegularCalls = 0;
  const supplied = typography((text, font, style) => {
    calls.push([text, font.weight, style]);
    if (text === accent && style === 0 && ++accentRegularCalls === 3) return NaN;
    return text.replaceAll(accent, 'E').length * 10;
  });
  assert.throws(() => wrapPedigreeText(`A ${accent}`, 20, supplied), {
    name: 'RangeError', message: 'Invalid native pedigree text width.',
  });
  assert.equal(accentRegularCalls, 3);
  const measuredTexts = ['A', 'A', 'A', 'A', 'A ', ' ', accent, `A ${accent}`, accent, accent];
  assert.deepEqual(calls, measuredTexts.flatMap(text => [[text, 400, 0], [text, 700, 1]]));
});
