// Separate synthetic mechanism probe. No heldout input or frozen instrument is executed.
// This is not a reduction, replacement primary result, qualification gate or new holdout.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const output = dirname(fileURLToPath(import.meta.url));
const candidate = '/tmp/pedigree-evaluation-candidate-4e2';
const { parsePedigree, layoutPedigree } = await import(pathToFileURL(join(candidate, 'packages/mermaid-clinical-diagrams/src/index.mjs')).href);
const digest = value => createHash('sha256').update(value).digest('hex');
const save = (name, value) => writeFileSync(join(output, name), typeof value === 'string' ? value : JSON.stringify(value, null, 2) + '\n', { flag: 'wx' });
const header = ['pedigree-beta', 'data synthetic', 'id DEV_ORDER', 'title "[Synthetic development order probe]"', 'source S "[Original synthetic development source]"'];
const persons = ['person A01 "[Dev A]" symbol=square source=S', 'person A02 "[Dev B]" symbol=circle source=S'];
const originalSource = [...header, ...persons, ''].join('\n');
const reversedSource = [...header, ...persons.toReversed(), ''].join('\n');
save('development-original.mmd', originalSource);
save('development-reversed.mmd', reversedSource);
const original = parsePedigree(originalSource);
const reversed = parsePedigree(reversedSource);
const originalBefore = JSON.stringify(original), reversedBefore = JSON.stringify(reversed);
const originalLayout = layoutPedigree(original);
const reversedLayout = layoutPedigree(reversed);
const repeat = layoutPedigree(original);
save('development-original-layout.json', originalLayout);
save('development-reversed-layout.json', reversedLayout);
const sort = nodes => nodes.toSorted((left, right) => left.id.localeCompare(right.id));
const nodeGeometry = layout => sort(layout.nodes.map(({ id, x, y, rank, symbol, radius, width, height, box }) => ({ id, x, y, rank, symbol, radius, width, height, box })));
const sem = document => ({ ...document, persons: sort(document.persons) });
const withoutX = layout => nodeGeometry(layout).map(({ x, box, ...rest }) => { const { x: boxX, ...boxRest } = box; return { ...rest, box: boxRest }; });
const checks = {
  canonicalFieldsEqualExceptPersonArrayOrder: JSON.stringify(sem(original)) === JSON.stringify(sem(reversed)),
  sameIdsRanksGlyphsSizesYAndBoxesExceptX: JSON.stringify(withoutX(originalLayout)) === JSON.stringify(withoutX(reversedLayout)),
  repeatedIdenticalInputDeterministic: JSON.stringify(repeat) === JSON.stringify(originalLayout),
  sourceInputsUnchanged: originalBefore === JSON.stringify(original) && reversedBefore === JSON.stringify(reversed),
};
let equality;
try { assert.deepEqual(nodeGeometry(reversedLayout), nodeGeometry(originalLayout)); equality = { status: 'pass' }; }
catch (error) { equality = { status: 'fail', name: error.name, code: error.code, message: error.message }; }
const receipt = {
  schemaVersion: 1, recordedAt: new Date().toISOString(),
  mode: 'separate development mechanism probe; two original synthetic founders; not a heldout rerun or reduction',
  candidateCommit: '4e2d82c7a52a1a910f44edd3fd07f1b03f94dc1a',
  packageEntry: join(candidate, 'packages/mermaid-clinical-diagrams/src/index.mjs'),
  nodeVersion: process.version,
  operations: { parsePedigree: 2, layoutPedigree: 3, render: 0, browser: 0, primaryStudySlots: 0 },
  originalSourceSha256: digest(originalSource), reversedSourceSha256: digest(reversedSource),
  originalNodes: nodeGeometry(originalLayout), reversedNodes: nodeGeometry(reversedLayout),
  exactCoordinateEqualityObservation: equality,
  controls: checks,
  primaryResultEffect: 'none; all six original failed primary endpoints remain failed',
  interpretation: 'Person source-order alone changes horizontal placement; no parentage, multiple births, native host, theme or long labels are needed for this effect.',
};
save('development-reproducer-receipt.json', receipt);
assert.ok(Object.values(checks).every(Boolean), 'All mechanism controls must pass');
assert.equal(equality.status, 'fail', 'The coordinate-invariance counterexample must remain visible');
console.log(JSON.stringify({ developmentProbeCompleted: true, coordinateEqualityStatus: equality.status, controls: checks, nodePositions: { original: receipt.originalNodes.map(({ id, x, y }) => ({ id, x, y })), reversed: receipt.reversedNodes.map(({ id, x, y }) => ({ id, x, y })) } }));
