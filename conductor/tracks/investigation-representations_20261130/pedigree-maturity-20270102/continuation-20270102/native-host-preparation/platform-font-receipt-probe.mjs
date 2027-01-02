// Harness-unit probe only: synthetic CDP responses are not Chromium observations.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import path from 'node:path';

const packagePath = process.argv[2];
const require = createRequire(path.join(packagePath, 'package.json'));
const { expect } = require('@playwright/test');
const source = await readFile(path.join(packagePath, 'test/browser/native-presentation.spec.mjs'), 'utf8');
const start = source.indexOf('async function platformFonts(page) {');
const end = source.indexOf('async function mount(', start);
assert.ok(start >= 0 && end > start);
const { platformFonts, expectPlatformFonts } = new Function('expect', `${source.slice(start, end)}; return { platformFonts, expectPlatformFonts };`)(expect);
const fonts = [
  { familyName: 'Synthetic Serif', postScriptName: 'SyntheticSerif', isCustomFont: false, glyphCount: 3 },
  { familyName: 'Synthetic CJK', postScriptName: 'SyntheticCJK', isCustomFont: false, glyphCount: 2 },
];
function fixture({ mismatch = false, fail = false } = {}) {
  const calls = []; let detached = false;
  const client = {
    async send(method, parameters) {
      calls.push({ method, parameters });
      if (method === 'DOM.getDocument') return { root: { nodeId: 1 } };
      if (method === 'DOM.querySelectorAll') return { nodeIds: mismatch ? [] : [2] };
      if (method === 'CSS.getPlatformFontsForNode') {
        if (fail) throw new Error('Synthetic CDP measurement failure');
        return { fonts: structuredClone(fonts) };
      }
      return {};
    },
    async detach() { detached = true; },
  };
  return {
    calls, detached: () => detached,
    page: {
      locator(selector) {
        assert.equal(selector, '#diagram-viewport > svg text > tspan, #diagram-viewport > svg text:not(:has(tspan))');
        return { async evaluateAll() { return [{ svgId: 'synthetic', text: 'Abc中文', cssFamily: 'serif', cssSize: '12px', cssWeight: '400' }]; } };
      },
      context() { return { async newCDPSession() { return client; } }; },
    },
  };
}

const normal = fixture();
const observations = await platformFonts(normal.page);
assert.deepEqual(observations[0].fonts, fonts, 'platform family, PostScript and glyph counts survive unchanged');
expectPlatformFonts(observations);
assert.equal(normal.detached(), true);
assert.deepEqual(normal.calls.map(call => call.method), ['DOM.enable', 'CSS.enable', 'DOM.getDocument', 'DOM.querySelectorAll', 'CSS.getPlatformFontsForNode']);
assert.throws(() => expectPlatformFonts([{ ...observations[0], fonts: [] }]));
assert.throws(() => expectPlatformFonts([{ ...observations[0], fonts: [{ ...fonts[0], glyphCount: 0 }] }]));
assert.throws(() => expectPlatformFonts([]));
expectPlatformFonts([...observations, { text: '   ', fonts: [] }]);
const mismatch = fixture({ mismatch: true });
await assert.rejects(() => platformFonts(mismatch.page), /inventories differ/u);
assert.equal(mismatch.detached(), true);
const failed = fixture({ fail: true });
await assert.rejects(() => platformFonts(failed.page), /Synthetic CDP measurement failure/u);
assert.equal(failed.detached(), true);
console.log(JSON.stringify({ scope: 'Synthetic CDP harness-unit checks; no browser execution',
  groups: 7, passed: 7, rawFontRecordsPreserved: true, missingEvidenceRejected: true,
  inventoryMismatchRejected: true, measurementFailurePropagated: true, sessionsDetached: true }, null, 2));
