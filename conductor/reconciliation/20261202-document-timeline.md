# Document and timeline delivery reconciliation — 2 December 2026

## Observed base and authority

Client date is Australia/Brisbane. Starting master for this increment was
`eec2e8c88e421b1845e16a10e9fc1b66c964a176`; no open PRs were observed before this
increment. The owner authorised new Conductor tracks, Granite assessment,
reversible implementation, normal checked merges and pruning. This is the
existing integration lane, with two non-overlapping implementation worktrees.

## Received work reconciled

| Delivery | Native receiving evidence | Remaining boundary |
|---|---|---|
| AcciMap #141 | `65ca2ba1411894b071fddd330e475f7fae4534dd` | Bounded workflow; no clinical qualification |
| Registration #143 | `f5bd7ff93418c8d591a616495a18000968e1a6b9` | Historical registration-pending fields superseded |
| Isolated DM02 #153 | `5cd9f558220fd4a5e9c41502f290b0ee9431b9de` | Shared production mapping and model qualification remain open |
| R01 #208 | `c532dc23faecb7eb1a59297f1ba066cd3d36dfa1` | Canonical renderer acceptance does not complete all presentation leaves |
| Timeline #225 | `eec2e8c88e421b1845e16a10e9fc1b66c964a176` | Source-bound baseline and study delivered; empirical comparison open |

Roadmap now registers received Track 15 and corrects Tracks 16–18 registration
state, preserving the prior pending observations. Track 17 separates isolated
DM02 receipt from the existing shared receiving agreement. Track 14's source
question now reflects the full, hashed PD2026_036 already recorded in #225;
policy applicability and local instruments remain with its profile owner.
The old dispatch and original verification receipts remain historical records.

## New delivery tracks

- [Track 19 / #226](../tracks/document-evidence_20261202/index.md): source/page/
  derived-text mapping and later document-model qualification; maps CAW01/02/08
  and FAW12.
- [Track 20 / #227](../tracks/timeline-comparison_20261202/index.md): frozen
  references and complete paired scoring/execution receipts; maps CAW03–12/21–23
  and FAW11/18.

Track 12 retains scientific design and admission, Track 13 canonical contracts
and assurance, Track 14 policy, Track 17 decisions and Track 18 display. Text-only
comparison has no whole-track dependency on document qualification. Parent #3
links are currently textual workstream references; native hierarchy is not claimed.

## Source work and current implementation state

Four Granite entries extend the existing model register. Four labelled document
candidates extend the dataset register. Exact revisions and source access/rights
limits are recorded; metadata retrieval is not payload admission, model inference
or hardware qualification. See [document models](../research/cognitive-autopsy/document-models.md).

The two bounded model-free adapters are received through
[PR #228](https://github.com/edithatogo/rcagent/pull/228). The
[local validation receipt](./20261202-document-timeline-validation.md) preserves
source/fixture identities, review repairs and 169 focused passes. Full local
validation failed in 52 existing socket/process tests; a direct AF_UNIX probe was
denied by the execution environment. The supported hosted matrix subsequently
passed as recorded below. No new canonical schema, model/runtime dependency, clinical
record processing or policy interpretation is part of this increment. The
existing weekly policy watch remains enabled; no second schedule is created.

## Hosted acceptance and receiving

The exact PR head was `ae98640556819f0aed0ff8f2f5f8d082ae58996f`. GitHub merged
it normally as `08a8c2666fec85ad160daa01c1586afa8f38737e`, at
2026-12-01 20:52:35 UTC (2 December in Brisbane). Its tree
`b4b32745828643b8f6edd72ffc5ae3f6258a2d8b` equals the independently reviewed
local checkpoint tree. Every published commit tree was matched to its local
counterpart; the [machine record](./20261202-document-timeline.json) retains that
map. The fixture freeze is published as `ee15a771b052cfda68cdd810789fdd014cc73869`,
before producer commit `2fdba3d1efdd5eb8c5547892a91e74e4901572d1`.

| Exact-head evidence | Result |
|---|---|
| [Quality matrix](https://github.com/edithatogo/rcagent/actions/runs/46741170233) | All required jobs succeeded; Linux Python 3.11 and 3.15.2 each 4,115 passed, 94.99% branch coverage; macOS 4,115 passed, 95.01%; Windows 3,854 passed and 261 platform skips |
| [Combined branch coverage](https://github.com/edithatogo/rcagent/actions/runs/46741170233/job/142982633175) | All four nonempty databases combined; 90% floor passed; report rounds to 95% |
| Mutation and profile in the same Quality run | 24/24 mutants killed, no excluded verdicts; 300 actual synthetic schema/provenance round-trips with CPU/allocation measurements |
| [Diagram suite](https://github.com/edithatogo/rcagent/actions/runs/46741170200) | 471 Node tests and 84 hosted browser tests passed |
| [Privacy](https://github.com/edithatogo/rcagent/actions/runs/46741170292), [dependency review](https://github.com/edithatogo/rcagent/actions/runs/46741170260), [CodeQL](https://github.com/edithatogo/rcagent/actions/runs/46741161633) | Succeeded; CodeQL analysis/upload success does not establish a zero alert count |
| [OpenGrep and Qodana](https://github.com/edithatogo/rcagent/actions/runs/46741171133) | Blocking OpenGrep: 87 Python files, 0 findings and 0 analysis errors. Qodana supplement: 3 advisory findings. Full-source Qodana: 174 advisories, 0 analysis errors, 293 files |

The Qodana logs expose aggregate counts only and no finding-level artifacts.
The agent's bounded changed-source/log review identified no required blocker;
it did not individually clear the 174 advisories or establish that they predate
this change. Semantic detection coverage and historical rule-registry parity
remain unestablished. Optional offline AI security runs
[46741171229](https://github.com/edithatogo/rcagent/actions/runs/46741171229) and
[46741161802](https://github.com/edithatogo/rcagent/actions/runs/46741161802)
were queued at receiving, not executed or represented as passes.

Independent checkpoint review accepted local commit
`8be5160383c82771d4260fce1309a964e2d45e95` and the exact published tree above.
The reviewer checked all seven checkpoint files, six component hashes, full local
log hash, test counts, preserved historical entries and evidence limitations.
The [validation receipt](./20261202-document-timeline-validation.md) identifies
code authors/reviewers; the additional security reviewer was `granite_model_review`.
All are agent reviews, with correlated-error limitations.

Native issues #3, #125, #126, #171, #207, #226 and #227 now carry a dated receiving
section. Original bodies and open states were preserved and read back after the
updates. This does not create native subissue/dependency relations or complete
the original empirical, display, decision or policy acceptance criteria.

## Pruning and resume boundary

GitHub automatically deleted `feat/granite-tracks-20261202`; fetch with pruning
confirmed the remote-tracking ref was removed. Both clean implementation
worktrees and their two local branches were removed after byte comparison to the
received source. The local integration branch was also removed after its full
commit/tree correspondence was preserved.

`codex/typing-native-conformance-20261113` remains at
`ad594e4e0003ce8d7ace8a9a124a52f10fead544`. Its tree equals the received #129
merge tree, but it was not deleted: the connector exposes no branch deletion,
and the browser action produced no verified change. This is a cleanup capability
limit, not a missing code receipt. The two testmon qualification branches are
retained deliberately because their different unreceived tips have no verified
disposal receipt.

DE01–DE02 and TC01–TC02 are received bounded software work. Both tracks stay open:
DE03–DE06 require exact runtime/data/device and conversion/retrieval evidence;
TC03–TC06 require admitted labels, actual method execution and empirical analysis.
The next document-model candidate is the pinned Docling v2 500M configuration
after a native-text baseline. Text-only rules/classical comparison remains
independent of complete document qualification. No weights, dataset payloads,
model inference, laptop benchmark, fine-tuning or clinical validation occurred
in this increment.
