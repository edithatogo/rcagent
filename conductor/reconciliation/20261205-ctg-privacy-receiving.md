# CTG privacy receiving proposal and open gates — 5 December 2026

## Status and authority

This is a receiving proposal for existing draft rcagent PR #230, under the
owner's instruction to implement, push and address its remaining blockers.
It proposes an immutable shared privacy-action revision for receiving tests.
It does **not** establish accepted default-branch adoption or merge readiness:
the current shared policy/image checks and the rcagent offline-runner gate
remain unresolved. The user retains integration and merge decisions.

Only saved synthetic CTG references and repository structural evidence were
used. No clinical records, clinical model weights, clinical inference or
prospective trial were used. The CTG producer, compatibility reader, fixtures,
tests, Python dependency lock and portable RCA skill remain unchanged.

## Receiving source and proposed change

The starting published CTG head is
`df291053d7dfd3b2addd8fdcd7d995051b3e4531`. Current master was received at
`c1284ddeda295b4fa389251c0bfc7d440a8ed9d7` through a clean two-parent merge.
The local merge is `6fceb4375abf5fb554ea566f13b4d40a536ef1b6`, tree
`6ffc5672a6e423ff0f74ac1d003b9c5b1203e6f8`, with those CTG/master parents
in that order. Its 27 changed files are inherited from master; independent
review verified that CTG implementation and evidence bytes are unchanged.

The subsequent change is limited to the privacy-action SHA and its obsolete
Python-runtime comment, plus this record. Inputs, events, permissions,
required checks and application dependencies are unchanged. The shared action
owns its isolated, source-verified Python 3.15.2 scanner environment.

The proposed action revision is
[`eedcefe1f1553f04c808541bf83ff2b925bb0dd6`](https://github.com/edithatogo/repository-standards/commit/eedcefe1f1553f04c808541bf83ff2b925bb0dd6)
from [standards PR #312](https://github.com/edithatogo/repository-standards/pull/312).
Its tree `f1e7f07fdbed5241841a5a50bb3fd5b81d0ba484` exactly matches local
receiving commit `7536d712fe9497e3fc8b9763e79e336e532b0791`.

During publication, another integration advanced the shared branch from
`c0810f9f8d783a8cedcb6da5e740ca66e52ba614` to
`c1832d01619d8d4d01dbf3e017886a15557d099c`, receiving main
`bceeac1eaee2cd44e1c134cf8ce011a3a8d6ddad`. The stale ref update was not
forced. The same two reviewed follow-up files were applied to that observed
head, preserving its recovery note and promptfoo lock update. The privacy
action, scanner, installer, privacy dependency locks and scanner tests are byte-identical
across this received main advance.

## Exact dispositions

The shared change uses the existing trusted registries; it changes no detector,
severity, profile, staged behavior or capacity relative to its shared base.
Moving from the older consumer pin also receives already-existing shared
runtime, trusted-review and secret-wrapper changes. Independent receiving
review confirmed the existing input/default contract remains compatible.

| Reviewed source | Exact disposition |
| --- | --- |
| Saved synthetic prototype | Two complete numeric FHR quality fields, `ambiguous_percent` and `signal_loss_percent`, computed from 4 ambiguous and 0 missing samples among 481 samples |
| Older implementation plan | One generic-key match whose captured value is an immutable, tracked Markdown-template basename; the rule starts on line 2050 while the captured basename occurs on line 2052 |

The prototype remains Git blob `382bc792744833a60a8c910208308ac2d136e175`,
document SHA-256
`0edfaf267a399d0f678fb64edf99a09ad5f0e03a0acfa2ef88f7cc808df2824a`.
The numeric registry binds exact blob/path/entity/line/Unicode-span/value-digest
identities. Its 146 records preserve all 144 earlier entries, occupy 128,621
bytes within the unchanged 128 KiB cap, and have SHA-256
`b5ede2406abfab6586715812917de7ab3137085b4ef13caa9451708c14f976f0`.

The historical filename admission binds commit
`083d70ea2feebd5d526b174463c3cb3dea7d693a`, the exact plan path, rule,
reported starting line and captured-value digest. It predates the CTG base.
The separate secret registry preserves all 136 earlier entries: 137 records,
105,924 bytes within its unchanged 128 KiB cap, SHA-256
`fd1bb86b822fc6dae75998f583dd706f55a296acbf259edbcf46e28b23cb0156`.
The immutable plan and template directory independently corroborate the
filename role. No source fixture was rewritten or reserialized.

Both dispositions passed independent agent engineering review. Actual scanner
controls preserve blocking for changed identities/content, staged sources,
sensitive-profile privacy matches and unreviewed neighboring positives. The
complete provenance, original failures, control cases and hashes are retained
in the [shared qualification record](https://github.com/edithatogo/repository-standards/blob/eedcefe1f1553f04c808541bf83ff2b925bb0dd6/conductor/tracks/privacy_secrets_rollout_20261110/ctg-numeric-review-2026-12-05.md).

## Executed privacy qualification and its limits

The final candidate's
[hosted behavioral and source-canary jobs](https://github.com/edithatogo/repository-standards/actions/runs/47520095212)
passed: **49 privacy tests and 40 secrets tests, zero skips**. Its source
canary scanned all four changed text files, with zero secrets, blocking
privacy findings or advisories. The tested PR merge
`809e45964d1baf13cc018cb4605293731a540132` has the exact candidate tree
`f1e7f07fdbed5241841a5a50bb3fd5b81d0ba484`.

A fresh scan of the reconciled CTG source range
`c1284ddeda295b4fa389251c0bfc7d440a8ed9d7..6fceb4375abf5fb554ea566f13b4d40a536ef1b6`
passed: zero secrets, 29/29 selected text files, zero blocking privacy findings,
two reviewed CTG spans and eight retained advisories. Its safe report SHA-256
is `1308dd4fa46ea8eeb79173fe1dcc6b7cf768ad960c9b5e862616d99d983ce9c2`.

Initial full-history attempts returned `scanner_failed_without_findings`.
Read-only inspection established that both full-depth clones were partial
clones with missing historical objects. Controlled acquisition fetched only
the existing missing object sets: 853 standards objects and 1,601 rcagent
objects. Zero remained missing; refs, HEADs, indexes, tracked files, Git
configuration and `FETCH_HEAD` were preserved. Scanner rules, history scope
and time limits were unchanged. The original error receipts remain retained.

After that repair, the complete rcagent audit exposed the historical filename
match. With its exact disposition, the same-scope audit at merge `6fceb437…`
exited **0**: one reviewed nonsecret, zero unreviewed secrets, zero blocking
privacy findings, two reviewed CTG spans and **78 retained advisories**.
The privacy scan covered **1,549 of 1,557 selected paths**, with eight unchanged
gaps: three submodules, three binary files and two non-UTF-8/binary documents.
Its status remains **incomplete**; a passing blocking gate does not certify
unsupported content. Candidate report SHA-256:
`c65df916e94529a06e3dcdd6483385dd3b99a957680d68403126110668223f0c`.
This scope precedes the proposed workflow/comment and this receiving record;
the resulting published head requires its own receiving check.

The final shared scanner's full audit of the reconciled standards tree also
exited 0: one already-reviewed tokenizer checksum, zero unreviewed secrets,
zero blocking privacy findings and 17 advisories across 1,090/1,090 text files.
Its SHA-256 is
`27f95c4fe674da9a6a7833752b1c166f507b746770331694c77b5c88ad16bb60`.
That pre-existing checksum disposition was not added by this CTG work.

## Repository validation and preserved failures

The existing locked validation, test, lint and assurance extras were installed
under Python 3.15.2 without changing the project lock. Commands executed:

```sh
uv run --no-sync python -m tools.validate_repository
uv run --no-sync python -m tools.full_validation
```

Repository governance passed. Full local validation exited 1: **4,696 passed,
52 failed and 12 skipped**, from 4,760 collected, in 128.68 seconds. Branch
coverage was **94.23%**, above the unchanged 90% floor. All **145 CTG tests**
passed. Ruff, formatting, ty, basedpyright, zero typing-debt enforcement,
security, Vulture, gremlin-source and deterministic benchmark gates passed
before pytest. The failures remain in unchanged prospective-session and Unix
HTTP transport tests where this environment denies `AF_UNIX` creation. They
were not suppressed or relabeled. Full local log SHA-256:
`60b2ee7af1832b53c1cfaf079e092cdbf97b09626c399874c9a2450e69df0199`.

The initial shared full local policy run likewise preserves three Unix-socket
failures: 1,598 discovered, 1,569 passed and 26 explicit Presidio capability
skips. The initial candidate's hosted policy suite subsequently passed. That
historical pass does not qualify the changed shared receiving head below.

Normal native commit guards ran from separately verified scanner checkouts;
no hook was bypassed. The inherited rcagent merge scanned 27 text files with
zero secrets or blocking findings and one retained advisory in an existing
Mermaid audit receipt. Both shared commits passed their staged guards.

## Open shared-policy, image and runner gates

The current [shared policy gate](https://github.com/edithatogo/repository-standards/actions/runs/47520095194)
**failed** after the incoming main change: 1,598 tests, 1,557 passed, 39
capability skips, one failure and one error in `test_offline_vendor_preparation`.
The committed lock bytes no longer match the vendor catalogue's policy-input
binding. Both the new lock and this mismatch are outside the CTG registry
changes. The failure remains an integration hold; no catalogue, review digest
or test was altered merely to make it pass.

The [current shared image job](https://github.com/edithatogo/repository-standards/actions/runs/47520095313)
also fails runtime-policy source verification before image execution. Its
selector requires the whole source snapshot to match its immutable pin except
for a pin-only workflow descendant; the receiving base already violates that
condition. A passing privacy canary does not qualify the shared image. The
existing #180/#302 source/image work retains ownership of coherent lock,
catalogue, immutable-source and image qualification.

The earlier CTG [offline job](https://github.com/edithatogo/rcagent/actions/runs/46822077479/job/143258008012)
cancelled after 24 hours without a runner (`runner_id: 0`, no steps). The
workflow remains byte-identical, Git blob
`27006fd66c483e2a324d0a4314948270c414608f`, requiring `self-hosted`, `linux`,
`x64`, `ai-security-offline`. The
[existing restoration receipt](https://github.com/edithatogo/repository-standards/issues/180#issuecomment-7433915865)
requires an authorised isolated host, the verified image/policy pair and exact
consumer entitlement. Current alternative hosted routes do not admit rcagent.

rcagent #244 is a Track 17 planning amendment, not a runner correction.
Standards #302's earlier image-control success and 48 independently executed
synthetic source-contract tests do not supply a CTG consumer runner receipt.
No runner was provisioned, alternate route enabled, gate weakened or repeated
rerun started by this continuation.

**Integration remains held** until the applicable shared qualification is
reconciled and the final CTG head has its required successful receiving checks,
including Offline AI security. This draft proposal is not approval of either
upstream adoption or clinical use.

## Research handoff and owner boundary

The saved research draft remains a separate `0.1.0-draft` / `raw_source`
contract from the prototype's `ctg-evidence-0.1` / `source` contract. The
reference/design handoff is received; the design chat can close from this
lane's perspective. A shared interpreting consumer still needs a separately
versioned, qualified mapping. The compatibility reader does not invent missing
calibration, chronology, annotations, model results or panel authority.

Track 12 owns the scientific/research contract, Track 13 owns engineering
assurance and source/clock evidence, and Track 14 may receive separately
qualified evidence. The shared registries own the exact numeric and filename
dispositions. Accountable humans retain clinical and organisational decisions;
the user retains integration and merge decisions. No merge, release or clinical
admission was performed by this lane.
