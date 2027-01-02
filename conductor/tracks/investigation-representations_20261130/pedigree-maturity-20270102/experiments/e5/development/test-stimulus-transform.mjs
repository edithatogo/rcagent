import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import test from 'node:test';
import { prepareGraphicalSvg } from '../stimulus-transform.mjs';
const require = createRequire(process.env.PEDIGREE_E5_TEST_PACKAGE);
const { JSDOM } = require('jsdom');
const fixture = '<svg xmlns="http://www.w3.org/2000/svg" width="991.25" height="620" viewBox="0 0 991.25 620" aria-label="hidden"><title>Nonvisual title</title><desc class="pedigree-source-metadata">Nonvisual source</desc><rect class="pedigree-background" width="991.25" height="620"/><g class="pedigree-people" data-id="A"><path d="M 20 30 L 40 50"/><text x="30" y="90">Ordinary label</text></g><g class="pedigree-reading-alternative"><text x="32" y="420"><tspan>Reading heading</tspan></text><text x="32" y="450"><tspan>Wrapped first line</tspan><tspan dy="20">second line</tspan></text></g></svg>';
const read = value => new JSDOM(value, { contentType: 'image/svg+xml' }).window.document.querySelector('svg');
test('native dimensions and retained graphical geometry are preserved', () => {
 const svg = read(fixture); const result = prepareGraphicalSvg(svg);
 assert.deepEqual(result.nativeViewBox, [0, 0, 991.25, 620]);
 assert.deepEqual(result.graphicalViewBox, [0, 0, 991.25, 420]);
 assert.equal(svg.getAttribute('width'), '991.25');
 assert.equal(svg.getAttribute('height'), '420');
 assert.equal(svg.querySelector('.pedigree-background').getAttribute('height'), '420');
 assert.equal(svg.querySelector('path').getAttribute('d'), 'M 20 30 L 40 50');
 assert.equal(svg.querySelector('text').getAttribute('y'), '90');
 assert.match(result.graphicalSvg, /Ordinary label/u);
});
test('wrapped reading lines remain distinct and nonvisual disclosures are removed', () => {
 const svg = read(fixture); const result = prepareGraphicalSvg(svg);
 assert.equal(result.readingText, 'Reading heading\nWrapped first line\nsecond line\n');
 assert.equal(svg.querySelectorAll('title,desc,metadata,.pedigree-reading-alternative,[aria-label],[data-id]').length, 0);
});
test('transformed reading coordinate system requires review', () => {
 assert.throws(() => prepareGraphicalSvg(read(fixture.replace('class="pedigree-reading-alternative"', 'class="pedigree-reading-alternative" transform="translate(0 10)"'))), /Transformed reading group/u);
});
test('missing reading group requires review', () => {
 assert.throws(() => prepareGraphicalSvg(read(fixture.replace('pedigree-reading-alternative', 'other'))), /One explicit native reading group/u);
});
test('nonzero native coordinate origin requires review', () => {
 assert.throws(() => prepareGraphicalSvg(read(fixture.replace('viewBox="0 0', 'viewBox="1 0'))), /Unexpected native viewBox origin/u);
});
test('crop outside native canvas requires review', () => {
 assert.throws(() => prepareGraphicalSvg(read(fixture.replace('y="420"', 'y="700"'))), /inside the native canvas/u);
});
test('nonfinite native dimensions require review', () => {
 assert.throws(() => prepareGraphicalSvg(read(fixture.replace('viewBox="0 0 991.25 620"', 'viewBox="0 0 NaN 620"'))));
});
