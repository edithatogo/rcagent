# Source and profile provenance

## Original skill

This is an adaptation of the owner's `mermaid-diagram-synthesizer` repository
skill from the Mermaid-Conductor work of 18 November 2026. The recovered source
was the complete `mermaid-conductor-T01-04.bundle`, at Git commit
`106c7227e9cec62bf9dd0b83e92bcfe063bc0a13`.

| Source | SHA-256 |
| --- | --- |
| Original Git bundle | `9d978153da52f5203380eb13344de9c907266581685747c30f69d6864304ecf4` |
| Original `skills/mermaid-diagram-synthesizer/SKILL.md` | `699cffe3b338da1da098dbb82a120053b46470a3b23da6752f46b06855fd67fe` |

The source was recovered from the owner's retained artifact, not an upstream
Mermaid release or a previously installed personal skill. Its Git history and
original artifact remain separate; this integration does not claim the original
overlay's hosted installation or production gates passed.

## What was adapted

The following profile mapping records the 2 December adaptation. The separate
[31 December workspace continuation](../../../conductor/tracks/investigation-representations_20261130/mermaid-conductor-workspace-20261231.md)
carries the complete original plan and harness in a pinned Mermaid submodule
at `.agents/workspaces/mermaid-conductor`. Its installation and execution
evidence are recorded separately. The adapted skill remains the rcagent
external-diagram entry point; the workspace supplies the distinct monorepo
profile and does not replace this adaptation's acceptance history.
The continuation uses `edithatogo/mermaid:conductor/mermaid-plan-20261231`.
Its received source-59 checkpoint is
`59baaad3910778091ea6f05c932940df7a129e67`: all 30 installed infrastructure
tasks, 88 harness cases with actual Chromium and zero skips, and the build,
type, lint and upstream unit gates passed. The
[retained hosted evidence](../../../conductor/tracks/investigation-representations_20261130/mermaid-conductor-hosted-20261231/52976203004/README.md)
belongs to that exact source. The older 25-task local checkpoint, timing failure
and then-unexecuted browser gates remain historical evidence.
[PR #353](https://github.com/edithatogo/rcagent/pull/353) received source59
with fresh installed-doctor and T01-01–04 checks. Six production tasks and
three provider tasks remained open.

The [1 January continuation](../../../conductor/tracks/investigation-representations_20261130/mermaid-conductor-continuation-20270101.md)
records the shared browser-launch and manifest-bound receipt repairs. Its
[machine record](../../../conductor/tracks/investigation-representations_20261130/mermaid-conductor-workspace-20261231.json)
identifies the current Gitlink and exact-source qualification. Historical
receipts do not transfer to a new source or another execution profile.

Retain the original four-stage context/grammar/layout/quality workflow, scoped
agent tasks, instance-owned state, real parser/renderer execution, source hashes,
explicit failed/unavailable gates and finite-evidence reporting. Add an audit
mode for existing external diagrams and issue/PR reconciliation.

Use rcagent's existing package and locked checks instead of copying an upstream
monorepo's orchestration, Conductor bootstrap, AST extraction, build topology,
package manager or provider. The original generated harness is preserved in the
source bundle; it is not an installed rcagent runtime. This adaptation changes
the execution profile, not the meaning of earlier test results.

| Original Mermaid-monorepo gate | rcagent external-diagram treatment |
| --- | --- |
| Pinned upstream checkout and extracted TypeScript contracts | Inspect the local package interfaces, exact lockfile, registration and content digest. No upstream checkout claim. |
| Chevrotain-only generated grammar adapter | Use each type's actual parser/validator; shared bounded grammar and specialised Bowtie/Domain Storytelling/BPMN parsers remain distinct. Do not rewrite working parsers solely to match the old scaffold. |
| 1,000 generated valid cases and 1,000 mutations | Preserve as an original profile requirement. The rcagent test suite has its own actual finite cases; no equivalent fuzz count is asserted. Add independent generated/property coverage only with a scoped contract and evidence. |
| Four themes and classic/hand-drawn looks | rcagent currently qualifies default/dark themes and its own layouts. Extra themes and hand-drawn rendering remain unqualified. |
| Measured lazy-bundle delta and eager-closure budget | Registration and lazy loaders are inspected/tested in rcagent; the original upstream 500-byte bundle-growth gate is not executed here. A new bundle/performance claim needs a measured baseline and its own fixture. |
| Structured grammar line/column errors | Inspect actual rcagent diagnostics. Do not claim the original adapter's complete positional-error contract without corresponding tests. |
| Browser geometry, accessibility and resources | Reuse actual Playwright measurements, reading alternatives and standalone resource rejection. Native browser zoom, every accessibility need and network isolation are not inferred. |
| Configured model worker / Gemini command bridge | No provider is installed or invoked. Use the available authorised coding agents; preserve model/data limits. |

## Primary references and compatibility

- [Mermaid new-diagram development guide](https://mermaid.js.org/community/new-diagram.html).
- [Pinned Mermaid 12.4.0 lifecycle](https://github.com/mermaid-js/mermaid/blob/9f93a44a36e46a36b1379f9de72fb1ee5684ee3f/packages/mermaid/src/Diagram.ts).
- [Mermaid accessibility](https://mermaid.js.org/config/accessibility.html).

Live documentation was inspected on 2 December 2026 and can describe a newer
release than rcagent's lock. Reproduce behavior against the installed pinned
version. The runtime integration keeps existing Mermaid MIT and vendored BPMN
notices; no third-party source or branded form is newly copied by this adaptation.
