# Complete Mermaid stack receiving candidate

## Composition and authority

The owner requested implementation and PR integration on 1 December 2026.
Receive the complete repaired stack through PR #211 with an ordinary merge,
preserving original commits and the independently landed security/cache work.
Original stack tip: `d5fa416cace631d574fcbc08732a72658cb084e8`.
Receiving master: `f9fd8e997d75fe2731326bee214fae402144de67`.
The original fourteen heads are recorded below; no branch deletion is intended.

| PR | Original head |
|---|---|
| 211 | 4699408fb1e585eff760f0aaf9cabacf0613ad96 |
| 212 | 314b8a5a4c26d3d18f307dcfaf17062b5de6a8ef |
| 213 | 2709d831dc0c2a404574d4089b2527dec1ef582e |
| 214 | c2209da464125d7b93e0fe141d002411ce45650f |
| 215 | 87550b1318d428820690627bc8e06b03bf70a1ee |
| 216 | 4eeb70dee259fc1058e2aa875c358c07e44e2389 |
| 217 | f73a81e796b8fe5663bc74f15eac8d54ded07bdf |
| 218 | 8a0dd03d7867c5494bf8d29f90f0ae5c1df5aec0 |
| 219 | 6a2c1aac2d2bc07bf5394bb4c4c99540f9fccb3a |
| 220 | 6892d5c85436f2c434c846c068881bdf0c28bea0 |
| 221 | 5f0d1a4fa71040b2a70481a5daa93b22cbec4c9d |
| 222 | f69bae1b5f6e5dd77aae64dc1947eec744e7b4ac |
| 223 | 28326a5c502aef79fb99881d8792fbd7cbedc231 |
| 224 | d5fa416cace631d574fcbc08732a72658cb084e8 |

Retarget descendants to master before advancing the foundation branch. After
the protected receiving merge, verify every original head is an ancestor of
actual master and read back native PR states. GitHub may mark descendants merged
through ancestry; that is not fourteen independently qualified master landings.
See [GitHub merge semantics](https://docs.github.com/en/pull-requests/reference/pull-request-merges).

## Source-identical security reference correction

Run [46440882400](https://github.com/edithatogo/rcagent/actions/runs/46440882400)
was rejected before jobs: GitHub reported that the called reusable workflow at
`4057d1a05f862b62abba308c4eced9e0018ac180` was not found. Anonymous GitHub can
display the file but identifies that commit as detached from a repository branch.

Replace only the two references in `.github/workflows/opengrep-sast.yml` with
`b224309002b8d6ff2e7c5818ac9ec93f9f3aaec4`, the accepted provider PR #242 merge.
Both provider commits have identical root tree
`6bc93ca223f780784f6b248a0194b41d5f40d415`: all 987 recursive entries and modes
match. The replacement is an ancestor of observed provider main
`a876dbd4438c9a7f7caceef954b1814899e6bf5b`. Scanner source, rules, permissions,
budgets and findings policy are unchanged.

The reusable workflow blob remains `be5c5f4858d0c5d3423f2a2482008916d374ec7a`;
the profiles action tree remains `9c02c04f1d1a4ed551756057a47b78c42fb950e2`.
The nested helper pin remains unchanged. No nested failure was observed in the
zero-job run; actual execution, not this source comparison, determines whether
that later step resolves. Do not substitute the different current provider main.

## Evidence and limits

The final stack already contains shared text/metadata bounds, Event Tree geometry,
extreme/subnormal XmR and Domain Storytelling corrections from PR #224. Its
435 Node / 81 Chromium case result belongs to its recorded source, not earlier
intermediate trees. The initial composed receiving tree preserves those implementation
bytes. Recheck applicable exact-head workflows on this composition and obtain
the standing acceptance, evidence-integrity and safety/privacy agent panel.

Offline AI jobs were queued at audit time and remain unexecuted evidence. Earlier
Qodana parser/receipt holds are distinct from workflow admission. The reference
repair is not a scan pass or residual-risk acceptance. Current hosted results and
any remaining holds belong in PR #211's receiving record before integration.
No clinical, timeline-model, release or deployment qualification is created.

## Receiving findings and bounded repairs

The first published composition, `539b1a2d34e8d15a0227e86b89b9bef2ec35e401`,
had tree `33334b3c60ed73c97d1b95d2e5d10bcaf4856ba0`. Its hosted Quality,
Mermaid, privacy and dependency-review workflows completed successfully. The
corrected reusable OpenGrep workflow executed; its portable job passed and the
unchanged nested Python helper resolved. Those observations close the earlier
workflow-admission diagnosis, not the separately failed full-source analysis.

Receiving review then reproduced source-configured external CSS in generated
SVG. The [standalone resource repair](../../../packages/mermaid-investigation-diagrams/docs/external-resource-repair-20261201.md)
rejects source configuration before Mermaid processing and checks generated SVG
before the supplied CLI/browser hosts save or mount it. Its author commit is
`658c984165c8152b218ef32b85cb42d934744c1b`; layout implementations and the
low-level registration API retain their previous scope. Local Node validation
passed 471 cases at 99.08% line / 91.77% branch / 99.80% function coverage, and
strict browser typing passed. Browser discovery found 84 cases; execution still
belongs to the final hosted candidate.

An independent acceptance/safety reviewer ran the 37 focused standalone/CLI
cases, including all twelve examples in both themes, and additional source,
CSS-encoding and prior-configuration probes. No concrete resource bypass was
found in the supplied host boundary. Raw third-party registration still accepts
host-controlled configuration, as the README now explicitly states.

The [Python scanner compatibility receipt](./python-scanner-compatibility-20261201.md)
records the separate inherited starred-vararg parsing failure and its repair.
Explicit typed positional stub signatures preserve the original test bodies,
keyword options and forwarding order. No lint/scanner rule, target scope, skip,
engine or threshold is changed. Both the direct `Unpack` spelling and a newer
engine were tested and retained as unsuccessful alternatives.

The unchanged full-source scanner then completed 285/285 targets, with no
analysis errors or skipped files and 174 advisory matches. Their actual source
contexts are retained in the [advisory review](./security-advisory-review-20261201.md);
this is not a zero-finding scan. The affected Python tests have the same 27 local
transport failures before and after the signature repair. Hosted supported-runner
execution, exact final head/tree and merge observations must be recorded on
PR #211; neither source parity nor this receipt pre-claims those results.

Review uses distinct acceptance, evidence-integrity and safety/privacy agent
roles. A reviewer who authored a repair is not its independent final reviewer;
shared context and unavailable exact model-build identifiers remain limitations.
The optional self-hosted Offline AI workflow remains unexecuted while queued.
No required check or confirmed source finding is waived by that observation.
