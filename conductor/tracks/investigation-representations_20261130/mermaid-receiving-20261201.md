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
intermediate trees. The composed receiving tree preserves those implementation
bytes. Recheck applicable exact-head workflows on this composition and obtain
the standing acceptance, evidence-integrity and safety/privacy agent panel.

Offline AI jobs were queued at audit time and remain unexecuted evidence. Earlier
Qodana parser/receipt holds are distinct from workflow admission. The reference
repair is not a scan pass or residual-risk acceptance. Current hosted results and
any remaining holds belong in PR #211's receiving record before integration.
No clinical, timeline-model, release or deployment qualification is created.
