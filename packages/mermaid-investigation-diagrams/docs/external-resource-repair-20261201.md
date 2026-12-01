# Standalone SVG resource-policy repair

## Scope and reproduced defect

Safety/privacy receiving review inspected local commit
`9f3091f754c203c83d6b7d62a6f383db82e026a2`, tree
`33334b3c60ed73c97d1b95d2e5d10bcaf4856ba0`, on 1 December 2026 UTC.
The receiving owner identified that tree as the content of its hosted candidate.
The reviewer did not infer hosted completion from that identity.

The public Mermaid registration API and `securityLevel: strict` allowed source
configuration to inject `themeCSS`. Both YAML frontmatter and an `init` directive
preceding the checked-in synthetic Bowtie example emitted an external URL in SVG
CSS while the previous forbidden-element query returned zero matches. The
payload used `& { background-image: url("https://example.invalid/synthetic-resource"); }`.
This established an emitted-resource capability, not an observed network request.
The jsdom reproduction did not enable resource loading or contact that URL.

Before implementation, `node --test test/cli.test.mjs` ran the existing control
and two new negative regressions: **1 passed, 2 failed**. Both negatives failed
with `Missing expected rejection`; the original CLI saved output instead of
rejecting the source configuration. Their exact payloads remain in that test.

## Repair boundary

The supplied CLI, example renderer and browser host now call the shared
`renderStandaloneInvestigationDiagram` wrapper. It checks source bounds and
extension identity, rejects configuration directives and all YAML frontmatter
before Mermaid processing, and selects its own strict light/dark configuration.
Source titles and accessibility text use the existing extension statements.

Before mounting or saving, SVG validation admits only the package's generated
element/attribute vocabulary. It rejects document types, processing instructions,
active/embedded elements, `href`, namespace/base overrides, external CSS URLs,
imports, font faces and image-set functions. Escaped and commented CSS is rejected
conservatively rather than decoded by another CSS parser. Literal labels and
evidence metadata remain text. Local fragment URLs remain permitted; actual
element references must resolve. Mermaid's unused theme selectors can reference
optional local gradients without introducing an external resource.

The lower-level external-diagram registration API remains unchanged. An arbitrary
third-party Mermaid host does not acquire this wrapper policy automatically.
The supplied browser host retains its Content Security Policy. This change is
neither a general SVG sanitiser nor a network-isolation/packet-capture result.
Rendered metadata retains source content and does not approve public disclosure.

## Validation and retained failures

Environment: Node **v24.22.3**, Mermaid **12.4.0**, TypeScript **7.0.2**, jsdom
**31.0.1**; locked existing dependencies, no dependency or coverage-policy change.

The first positive-path run found an overstrict check against unused dark-theme
gradient references. A later full run found that the new header guard omitted
BPMN's documented direction token. Both were corrected without weakening external
resource rejection: stylesheet fragments remain local, element references still
resolve, and the established diagram parser validates header arguments.

| Check | Observed result |
|---|---|
| `npm run test:coverage` | **471 passed, 0 failed**, no skipped/cancelled/todo cases |
| Existing coverage gates | Unchanged: 90% lines, 85% branches, 95% functions |
| Measured total coverage | **99.08% lines, 91.77% branches, 99.80% functions** |
| New standalone module | **100% lines, 96.92% branches, 100% functions** |
| `npm run check:browser` | Passed strict browser-host typing |
| `npx --no-install playwright test --list` | **84 cases discovered** across the existing projects; discovery is not execution |

The Node tests render all twelve extension examples in both themes through the
new boundary. Negative cases cover mixed case, CSS escapes/comments/continuations,
XML entity decoding, relative/protocol-relative/data URLs, imports, font faces,
image-set, `href`, base URLs, active elements and invalid renderer identity.
The CLI tests require existing output to remain unchanged on rejection.

Actual browser execution was not performed by this repair agent. The receiving
owner reported a blocked local Chromium download; fresh hosted browser execution
is required. The additional browser test checks both source attack forms through
the real host, retained mounted output and absence of requests to the synthetic
probe host. Its discovery is not a successful network or browser observation.
Earlier 435-Node/81-browser results retain their original source identities.

## Tested source identities

SHA-256 values below bind the repaired implementation and regressions; the
receiving commit and fresh hosted results must be recorded by the integration
owner after this source commit is composed with other work.

| Path relative to package | SHA-256 |
|---|---|
| `src/standalone.ts` | `9edd42bfeb3c25ae7e425c218ab305ff077953beead7083a9dd36d0637737fbe` |
| `src/index.ts` | `a7fd9becd41c68d5b7eaa3630ed8ba6e98f608e9846cc5fb5aee55d37779dc78` |
| `scripts/render.mjs` | `53bcebe86e7e6cba112980cec81f7dc6ac0948277b19c8544fd9972cc279b269` |
| `scripts/render-examples.mjs` | `a5ddc635153b72ba20941b90598df88df8cb2e0b1911bb1f7ef9327192f9559e` |
| `scripts/browser-entry.ts` | `12182ecdfb727ab9974092cb0c21a19e10a3dbeae1e9d6fa23ca03b92ebe4453` |
| `test/standalone.test.mjs` | `84c8d68254a4ca45fedb491dfe0c07051acefde21d296fa52fd616e9808c2d5f` |
| `test/cli.test.mjs` | `70ddb89880a14ef6fe30379a96a634282e2fb69901a8ba9a3fea59066ffe28c6` |
| `test/browser/diagrams.spec.mjs` | `e3ce69c008dd279aefdb58b9c7469d343b96cd5d046ba9b4d282aa030adf4486` |

The safety reviewer became this repair's author and is not its independent final
reviewer. Another agent role must inspect the changed source. No source admission,
Qodana, Offline AI, protected-merge, clinical or deployment outcome is granted by
these local tests. The receiving owner retains those distinct gates and observed
failure/queue states. Roll back this bounded package change independently, while
retaining the reproduced vulnerability and its unresolved status if reverted.
