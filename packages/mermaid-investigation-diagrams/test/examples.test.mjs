import test from 'node:test';
import assert from 'node:assert/strict';
import { readdir, readFile } from 'node:fs/promises';
import { JSDOM } from 'jsdom';
import { investigationDiagrams, registerInvestigationDiagrams } from '../dist/index.js';

const dom = new JSDOM('<!doctype html><html><body></body></html>');
globalThis.window = dom.window;
globalThis.document = dom.window.document;
globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
const { default: mermaid } = await import('mermaid');
await registerInvestigationDiagrams(mermaid);
const examples = new URL('../examples/', import.meta.url);
const files = (await readdir(examples)).filter(file => file.endsWith('.mmd')).sort();

test('each registered extension has an executable example', () => {
  assert.deepEqual(files.map(file => `rcagent-${file.slice(0,-4)}`).sort(), investigationDiagrams.map(d => d.id).sort());
});
for (const file of files) for (const theme of ['default', 'dark']) {
  test(`actual Mermaid parses and renders ${file} in ${theme}`, async () => {
    const source = await readFile(new URL(file, examples), 'utf8');
    mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', theme });
    assert.equal((await mermaid.parse(source)).diagramType, `rcagent-${file.slice(0,-4)}`);
    const { svg } = await mermaid.render(`example-${file.slice(0,-4)}-${theme}`, source);
    const parsed = new dom.window.DOMParser().parseFromString(svg, 'image/svg+xml');
    assert.equal(parsed.querySelector('parsererror'), null);
    assert.equal(parsed.querySelector('script, foreignObject, image, a'), null);
    assert.ok(parsed.querySelector('text'));
    assert.ok(parsed.documentElement.getAttribute('viewBox'));
    assert.doesNotMatch(svg, /(?:NaN|Infinity)/);
    assert.ok(parsed.querySelector('title'));
    assert.ok(parsed.querySelector('desc'));
  });
}
