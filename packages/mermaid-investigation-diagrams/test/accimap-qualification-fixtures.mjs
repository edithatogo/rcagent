/** Synthetic qualification inputs; converted companion sources stay owned by Track 15. */
import { readFile } from 'node:fs/promises';

const converted = await Promise.all(['healthcare', 'original'].map(async name => ({
  name: `canonical-${name}`,
  source: await readFile(new URL(`../../../evaluation/accimap/workflow-20261220/${name}.mmd`, import.meta.url), 'utf8'),
  scope: 'Track 15 synthetic companion conversion',
})));

const longLabel = 'Synthetic notification handover with an unresolved timing discrepancy. '.repeat(12) + 'UnbrokenSyntheticLabel'.repeat(12) + ' 漢字 é';
const longSource = [
  'accimap-beta',
  'title "Synthetic long-label AcciMap"',
  'accTitle "AcciMap long labels and competing explanations"',
  'accDescr "Synthetic renderer exercise. Supplied relationships remain analyst assertions; two competing explanations, disconnected factors and empty levels remain visible."',
  `option levels=${JSON.stringify(['Policy and commissioning context', 'Regulators and associations', 'Hospital management — ' + 'declared governance scope '.repeat(8).trimEnd(), 'Equipment and environment', 'Staff and local work', 'Patient and activity'])}`,
  `node policy factor ${JSON.stringify(longLabel)} level=1 status=unknown canonicalId="synthetic-policy"`,
  'node route factor "First explanation: notification routing" level=3 status=contested evidence=["synthetic-A"] counterevidence=["synthetic-B"] uncertainty="Timing disputed"',
  'node alternative factor "Competing explanation: recording lag" level=3 status=hypothesis uncertainty="Recording time may differ from availability"',
  'node equipment factor "Disconnected equipment question" level=4 status=unknown',
  'node outcome event "Simulated notification unavailable to the team" level=5 status=supported evidence=["synthetic-C"]',
  'node further event "Second reported outcome remains an account" level=6 status=unassessed',
  `edge proposed policy -> route ${JSON.stringify('Declared possible influence — ' + 'source comparison remains unresolved '.repeat(12))} kind=causal status=hypothesis uncertainty="Insufficient evidence"`,
  'edge contribution route -> outcome "Declared contribution" kind=causal status=contested evidence=["synthetic-A"] counterevidence=["synthetic-B"] uncertainty="Competing explanations retained"',
  'edge competing alternative -> outcome "Alternative contribution" kind=causal status=hypothesis uncertainty="Requires source review"',
  'edge samelevel route -> alternative "Relationship between competing accounts" kind=context status=unknown',
  'edge feedback outcome -> policy "Reported feedback path" kind=context status=unassessed',
  'edge second outcome -> further "Declared outcome relationship" kind=causal status=hypothesis uncertainty="Not causally verified"',
].join('\n') + '\n';

const boundedSource = [
  'accimap-beta',
  'title "Synthetic AcciMap at the 128-node and 256-edge limits"',
  'accTitle "AcciMap bounded complexity with complete reading alternative"',
  'accDescr "Rendering stress exercise only. Every supplied node and edge must remain available at intrinsic text size with scrolling. Counts do not establish facilitator usability or clinical qualification."',
  'option levels=["Government and policy","Regulatory bodies and associations","Hospital management","Physical and technical environment","Staff and operators","Patient and activity"]',
  ...Array.from({ length: 128 }, (_, index) => `node n${index} ${index === 127 ? 'event' : 'factor'} "Synthetic item ${index}" level=${index % 6 + 1} status=${index % 2 ? 'hypothesis' : 'unknown'} canonicalId="s-${index}" uncertainty="Review needed"`),
  ...Array.from({ length: 256 }, (_, index) => `edge e${index} n${index % 128} -> n${(index + (index < 128 ? 1 : 17)) % 128} "Path ${index}" kind=causal status=${['supported', 'hypothesis', 'contested'][index % 3]} evidence=["E${index}"]${index % 3 === 2 ? ' counterevidence=["C"]' : ''} uncertainty="Unverified assertion"`),
].join('\n') + '\n';

export const accimapQualificationFixtures = [
  ...converted,
  { name: 'long-labels-and-competing-explanations', source: longSource, scope: 'Synthetic rendering-only stress case; no canonical admission claim' },
  { name: 'bounded-complexity-128-256', source: boundedSource, scope: 'Synthetic rendering-only bounds; no facilitator-usability claim' },
];
