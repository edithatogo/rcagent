# Frontier assurance implementation plan

## Current conformance transport maintenance — 29 December 2026

FAW04 maintenance / [#125](https://github.com/edithatogo/rcagent/issues/125)
owns the [bounded authentication repair](./conformance-auth-20261229.md).
On master `28a710b21b0e7782e4d9eec4018178c931ff5ef0`, the pinned official
validator and complete project profile passed, while the unauthenticated live
GitHub lookup returned HTTP 403 with a rate-limit message. The receipt correctly
retains `current_conformance: false`; this availability failure also appears in
earlier retained receiving records.

The repair uses the workflow's existing read-only job token only for the fixed
HTTPS GitHub API requests. It preserves the pinned revision, mandatory live
drift result, explicit unavailable/offline states and every acceptance threshold.
The scoped source, synthetic request-contract cases and validation are recorded
in the maintenance contract. The initial failed receiving artifact remains
historical evidence; a successful local request test cannot replace live CI.

The frozen source passed 68 focused drift/runner cases, Ruff check/format, ty
and strict basedpyright with zero diagnostics. The preceding 10 failed / 58
passed new-contract run remains preserved. Validation manifest SHA-256:
`0970dddcefccf459aa9ef2a7e878b246ff8eae4135c2e149501f24204be97da2`.
Independent transport/source review matched the five-file freeze and found no
blocking finding. The contract records local execution; publication, hosted
conformance and receiving-master observations remain later events.

- [ ] Observe the repaired revision's actual hosted conformance receipt and
  unchanged required checks, then complete ordinary protected receiving.
- [ ] Confirm the receiving master with its own receipt before describing live
  current conformance as restored.

This maintenance leaf leaves the archived Track 00 conformance contract and
all scientific, model and clinical qualification decisions intact. The
concurrent IR05 change-analysis companion has its own Track 18 source and PR.
See [#341](https://github.com/edithatogo/rcagent/pull/341) for that separate view.

## Current Codecov receiving result and branch alignment — 18 December 2026

- [x] Receive PR #285 through the ordinary protected merge at
  `cdf61824ffb6476a45c622a66e485c857fc134ac`, with the reviewed source tree
  unchanged. The complete supported four-lane native run, combined measurement,
  single retained upload, processed report and genuine receiving-master status
  qualify the recorded Python scope. Three-role source review is complete.
- [x] Preserve the initial local socket failures, both hosted Windows failures,
  original SAST finding, old held report, PR provider-status gap and queued
  Offline AI check as distinct observations. The earlier preparation checklists
  below remain dated snapshots; they do not reverse this receiving result.
- [ ] Align the provider default with Git's `master` through the documented
  `codecov.branch` key. Validate the configuration and fresh hosted candidate,
  then observe the actual receiving report and provider default after ordinary
  merge. A source declaration alone does not prove a dashboard repair.

See the [receiving evidence and bounded follow-up](./codecov-publication-20261218.md#receiving-master-acceptance-and-default-branch-follow-up--18-december-2026).
This follow-up adds no estate scope and leaves Track 13 in progress.

## Codecov publication integrity — 18 December 2026

- [x] Reconcile the existing master report against actual native execution,
  OIDC logs, the provider-retained payload and exact Git source. The report is
  held: three partial lines became full hits and the multi-root XML export lost
  unambiguous source coverage. Preserve the historical research JSON and receipt.
- [x] Add source/database-bound canonical export and an isolated publisher for
  the existing required four-lane combined measurement, retaining all native
  commands, matrix inputs and 90% floors. Keep PR #273 dependency files separate.
- [ ] Complete source/full native validation and three-role agent review of the
  exact candidate, retaining unavailable checks and failed attempts. Local
  focused measurement passes 121 tests and the unchanged 90% floor; the original
  full run and mutation invocation retain their AF_UNIX failures. Supported
  hosted native acceptance remains pending.
- [ ] Observe exact-head and receiving-master native checks, the intended single
  artifact/upload, matching processed source/line/partial states and the genuine
  provider-issued status before adding an estate qualification receipt.

See [the bounded engineering record](./codecov-publication-20261218.md).
This change does not qualify native model execution, clinical use, a research
study or any other open Track 12/13/14 requirement.

Continue automatically through ready tasks, review and bounded rework. Do not ask for routine approval. Record the recommendation and supporting evidence; the safe default is a bounded synthetic/local result with unqualified capabilities withheld. No failure authorises relaxing a gate or reusing a contaminated holdout.
## Repository-review incorporation — 16 November 2026

The [recommendation map and implementation order](./recommendations-20261116.md)
and [machine-readable planning view](./execution-order-20261116.json) refine the
existing 24 work packages; they do not add a parallel queue. The
[incorporation receipt](./recommendations-evidence-20261116.md) distinguishes
documentation delivery from pending implementation. D0 ownership and acceptance
remain unchanged. AcciMap #139 and HEAPS #140 retain their separate owners and
track namespaces; the coordinator reconciles their shared registration.

- [x] Follow-up to accepted FAW01 (R01): canonical renderer admission merged in [PR #208](https://github.com/edithatogo/rcagent/pull/208), source head `07348711db655cda07233e496d5fb65436de49c8`, merge `c532dc23faecb7eb1a59297f1ba066cd3d36dfa1`. Preserve the historical focused/local receipt and its failures. This confirms receipt of the repair, not timestamp-format or clinical qualification. See [current reconciliation](../../reconciliation/20261201-timeline.md).
- [x] FAW06 maintenance / CAW02/08 (R02): measured validator construction and duplicate-ID checks in `tools/evidence_core.py`; added byte-keyed `@lru_cache(maxsize=4)` `_compiled_validator` (leaving `load_schema()` returning a fresh mutable dict and invalidating on schema-file changes) and replaced `list.count` O(n²) duplicate detection with `collections.Counter` O(n) (preserving single error per duplicate ID and all versioned hash contracts). Before/after local measurement: 50 valid `validate_record` calls dropped from 4,863.38 ms (97.268 ms/call) to 188.83 ms (3.777 ms/call) warm-cache (~25.8× faster); 501-role call dropped from 166.17 ms to 58.43 ms (~2.8× faster); standalone 2,001-ID duplicate check dropped from 96.22 ms to 0.418 ms (~230× faster). Verified with 69 passing evidence tests (including 3 new TDD tests), Ruff check/format, and strict basedpyright (0 errors, 0 warnings). The completed typing migration remains accepted.
- [~] FAW18 / FA12–13 delivery metadata (R07): bounded deterministic status-view generator (`tools/capability_status_view.py`) derives distinct release, implementation, synthetic test, benchmark, workflow and operational axes directly from `conductor/capability-profiles.json`, `evaluation/runtime-lab/registry.json`, `evaluation/multimodal/registry.json` and optional supplied receipts, defaulting missing/invalid evidence to `unknown` without promoting operational claims (`tests/test_capability_status_view.py`). No duplicate manual registry or model qualification is introduced; stale-doc reconciliation and actual workflow/operational receipts remain open.

The 16 November ordering below is historical: D0–D3 and bounded D4/D5 software are now received. R01 is received. Current priority is the bounded timeline study and outstanding owned qualification gates;
qualified component comparisons and final-output admission support selected D6
composition, then D7 evidence and conditional D8 extensions. Source/rights,
profile and dependency preparation may run in assigned parallel scopes. A
text-only deterministic D6 need not wait for every optional model, OCR or process
experiment. Later implementation remains pending coordinator file-scope
assignment under existing authority, rather than being claimed by this plan.

## Phase A: Repair and strict engineering

- [x] FAW01: repair typed entity/relationship references and add adversarial regression tests (FA01; evidence core and its tests; PR127 merged, hosted Quality43400688051 passed).
- [x] FAW02: replace unsafe public relabelling with an explicit public-view boundary; document compatibility and canary tests (FA02; accepted with PR127).
- [x] FAW03: correct portable templates, hash-bind current admission and enforce selection/package invariants; preserve historical quarantine (FA03; accepted with PR127).
- [x] FAW04: lock CI installation; broad Ruff plus format; strict basedpyright and measured legacy baseline with no growth (FA04; accepted with PR127, remaining debt belongs to FAW06).
- [x] FAW05: add Hypothesis, pytest-gremlins, Scalene, Bandit and Vulture with real invocations and meaningful failure behaviour (FA05; accepted with PR127).
- [x] FAW06: complete active source/test typing migration. All 3,198 remaining diagnostics are removed across 153 Python files; the baseline and allowances are empty, and explicit Any is an error. Checked raw boundaries, typed receipts and reviewed package/lifecycle APIs preserve rejection ordering and single-use witnesses. Source `c3d26b0c70a65f06dcab9f878db99d351de7b758` passed all nine Quality jobs in [run43553845148](https://github.com/edithatogo/rcagent/actions/runs/43553845148), plus dependency/privacy/conformance. Current runtime identities are distinct from unchanged consumed research source/protocol/review/results. See [completion evidence](./typing-completion-evidence.md); final documented-head checks and protected delivery remain required and will be recorded on [PR #131](https://github.com/edithatogo/rcagent/pull/131).
- [x] Checkpoint A: source engineering acceptance verified by local/hosted gates and three-role agent review, with rollback notes and immutable receipts. Final publication requires the exact documented-head gates and protected merge on [PR #131](https://github.com/edithatogo/rcagent/pull/131); the receipt distinguishes that delivery step from observed source acceptance.

## Phase B: Incremental component demonstrations

- [x] FAW07 / D0: deterministic synthetic evidence demonstration and inspectable receipts (CAW02/08, FA06) delivered in [PR #144](https://github.com/edithatogo/rcagent/pull/144), merged as `d3c10d607470c9a50c5410030b80aeab2cfa5430`. The [observed acceptance receipt](./faw07-d0-acceptance-20261116.md) records all nine successful source-head Quality jobs, dependency/privacy success, automatic master conformance and contract gates A0–A5. Original worker heads, oracle labels and failed observations are preserved. D0 qualifies synthetic identity and byte-span inspection only.

  The [16 November source record](./faw07-d0-completion-20261116.md) retains
  the direct owner authority, contract repairs, 130 focused passing tests and
  three-role agent review. [Coordination](./faw07-d0-coordination.json) records
  actual merge acceptance and the superseded worker handoffs. Later stages were
  not started under this D0 assignment.
- [x] FAW08 / D1: bounded dates/times/units/negation and exact source-span extraction, including invalid/ambiguous expressions (CAW02/04/08), delivered through [PR #148](https://github.com/edithatogo/rcagent/pull/148), merged as `33ab6d20f294fd86de2b39659aea53b0941e80e9`.
  The [observed D1 acceptance](./faw08-d1-acceptance-20261117.md) records all nine source-head Quality successes, dependency/privacy success, protected merge and automatic master conformance. The [source completion record](./faw08-d1-completion-20261116.md) preserves 195 focused passing tests, the unchanged 28-case independent oracle, three-role agent review and failed observations. This contributes to CAW02/04/08; Checkpoint B and wider clinical/model qualification remain open.
- [x] FAW09 / D2: demonstrate timeline/partial-order assembly with event, recording and recipient-availability clocks; preserve disagreement and unknown order (CAW10, CS03).
  Delivered through [PR #150](https://github.com/edithatogo/rcagent/pull/150), merged as `8bf94873af22730e445fcbb1b7fb748cfd16ed25`. The [observed D2 acceptance](./faw09-d2-acceptance-20261117.md) records all nine final-head Quality successes, dependency/privacy success, normal protected merge and automatic master conformance. The [source completion record](./faw09-d2-completion-20261117.md) preserves 212 passing D2 tests, the unchanged 34-case oracle, three-role review, local socket failures and the corrected timestamp false positive. The [contract](./faw09-d2-contract.md) retains caller-declared linkage and bounded uncertainty; D3, Checkpoint B and wider qualification remain open.
- [x] FAW10 / D3: demonstrate decision-time packets and patient/family concern traceability; exclude future outcome/appraisal from retrieval, verification and rendering (CAW10/20). Delivered through [PR #155](https://github.com/edithatogo/rcagent/pull/155), merge `54c67551db71`; [observed acceptance](./faw10-d3-acceptance-20261117.md) records the nine green source-head Quality jobs, dependency/privacy checks and successful master conformance. Synthetic-only, no actual clinical knowledge/authority or model qualification.
- [ ] Checkpoint B: pass the finite oracle suite and property/metamorphic tests; publish precision/recall and abstention on held-out component examples without calling them clinical validation.

## Phase C: Measured triangulation and hallucination reduction

- [ ] FAW11 / D4: compare regex, token/section/ConText NLP, conventional classifiers and structured local generation with the same case-family split and labelled resources (CAW04–09/21).
  **Bounded comparator software delivered:** [PR #156](https://github.com/edithatogo/rcagent/pull/156), merged at `e420392480c2` after full exact-head checks and master conformance. [Acceptance receipt](./faw11-d4-infrastructure-acceptance-20261117.md). A source-scoped event-kind input projector, deterministic regex arm, explicit unavailable method states, split/provenance checks, complete-denominator scoring and `d4-demo` are implemented. PR #160 subsequently added ConText-style rules and a fixed sparse perceptron at merge `3a5ee4385566bbb90ee4f031839d23b4f86e7d8f`. The generative arm, paired target-domain study and model/clinical qualification are **not complete**; leave FAW11 unchecked.
- [ ] FAW12 / D5: test document text/layout/OCR and structured event-log agreement; differentiate duplicated source representations from independent evidence. CAW15 applies only to the optional synthetic-world rendering experiment; CAW16 applies to source-to-trace work. Neither is a universal prerequisite for a source-native text packet. Admit an optional maintained parser only for a measured ingestion need (R04). **Bounded synthetic comparator delivered** in [PR #158](https://github.com/edithatogo/rcagent/pull/158), merged at `73d61b8a9a70` with nine green source-head Quality jobs, dependency/privacy and master conformance. [Observed software acceptance](./faw12-d5-bounded-acceptance-20261118.md). **FAW12 remains unchecked:** actual native/layout/OCR and structured-log execution, source-independence verification and clinical validation not performed.
- [ ] FAW13: compare single model, same-model critic, diverse-model verifier and independent rule/NLP checks; score joint failures and useful disagreement (CAW21/22).
- [ ] FAW14: freeze and test claim admission, opposing-evidence retrieval, critical-omission audit, calibrated abstention and bounded repair; reverify final prose. Test correction/withdrawal propagation to dependent claims, views, exports and action justifications while retaining unaffected outputs and immutable history (R05/R08; CAW08/10/20, with CAW09/21 for included generative arms). Controlled experiments CAW11/12 are research comparisons, not prerequisites for every deterministic renderer.
  **Bounded deterministic software added:** `tools/faw14_claim_propagation.py` (`tests/test_faw14_claim_propagation.py`) validates claim admission (`admitted`, `contested`, `needs_review`, `withdrawn_support`, `insufficient_evidence`), flags unreferenced required critical sources, and computes cycle-safe transitive correction/withdrawal propagation across claims, views, exports, and action justifications while retaining unaffected outputs and immutable SHA-256 history digests. Empirical/generative/clinical qualification remain open; FAW14 stays unchecked.
- [ ] FAW15: validate actual local data/egress/log/cache isolation with canaries and adversarial traffic; isolated-host tests remain external-environment work, not paper evidence.
- [ ] Checkpoint C: retain a simpler arm if additional models/modalities fail the predeclared error/coverage/burden contrast. No majority vote overrides a failed deterministic boundary.

## Phase D: Frontier evidence and death-review composition

- [ ] FAW16 / D6: compose individually qualified components into a reproducible investigation/death-review packet; test propagated errors, source corrections/withdrawals and reviewer corrections (R06/R08; Track 14 DR-04–12 and CA08–CA12). Prepare packet fixtures after D3; acceptance requires the renderer follow-up, FAW14 final-output checks and qualification of every included component. CAW19 applies only to included process studies and CAW21 to included generative arms; optional D4/D5/process experiments do not block a qualified text-only packet. Consume AcciMap/HEAPS handoffs through their existing owners.
- [ ] FAW17 / D7: execute a frozen external/temporal holdout against a competent same-model prompt, portable skill, strongest conventional baseline and staged system (CAW22).
- [ ] FAW18: report case-clustered uncertainty, material-error/omission/coverage metrics, severe errors, concern fidelity, false blocking, model costs, hardware resources, correlated judges and failure denominators; refresh comparator literature at freeze. Admit applicable LRRT/IGZ rubric items with source/version/rights and rating-reliability evidence; derive capability cards from existing receipts (R07/R09).
- [ ] FAW19: observe appropriate users/reviewers only for claims requiring workflow, judgement or patient-benefit evidence; agent engineering review continues independently. Consider ordinary review versus a deterministic viewer versus viewer plus generated assistance, with randomised/counterbalanced allocation, unsupported-claim detection, correction time and reliance measured where feasible (R10).
- [ ] Checkpoint D: publish a research qualification or rejection card for an exact task/configuration. A frontier claim requires useful improvement over current relevant baselines, not just a new architecture.

## Phase E: Beyond-frontier hypotheses and selective Rust

- [ ] FAW20: run the ADR's bounded Rust spike for streaming evidence/span/temporal validation or a local worker boundary; compare parity, memory, p95 latency, packaging and maintainability.
- [ ] FAW21 / D8: evaluate uncertainty-aware temporal/process reconstruction and active evidence questions at fixed evidence budget (CAW17–19/24); use Voiage/Rust4PM only through admitted interfaces.
- [ ] FAW22: evaluate action mechanism and recurrence/effectiveness monitoring; measure workflow effects separately from text quality and causal patient benefit (CA12).
- [ ] FAW23: replicate promising effects across a new source/jurisdiction/hardware condition and assess drift, distribution shift and calibration failure.
- [ ] FAW24: attempt adaptation only after error analysis justifies it; compare against the strongest untuned arm, with frozen family splits and rejection criteria (CAW23).
- [ ] Checkpoint E: retain negative findings; revise scientific hypotheses prospectively. 'Beyond frontier' is a research aim until evidence supports a bounded claim.

## Execution, dependencies and rollback

Phase A may run in parallel with public-source planning and fixture design. B consumes repaired source/provenance boundaries. C consumes qualified extraction/view contracts; D consumes its qualified components and Track 14 applicability. E experiments are conditional and never block a useful deterministic timeline product.

FAW01–05 are accepted in merged PR127 after complete hosted Quality, dependency,
privacy/secrets and official conformance success. FAW06 was delivered through
PR #131 at `419c04d7e1c0a16e924e0b7058604671855625a2`; final-head Quality43555675618
and merged-master Quality43556852077 both passed all nine jobs, with
privacy/secrets and official conformance success. This updates the Phase A
publication-time statements above without rewriting their source receipts.
The 16 November bounded D0 completion assignment is delivered and accepted;
FAW08 / D1 is accepted through PR #148 under the subsequent explicit D1 assignment; FAW09 / D2 is accepted through PR #150 under the subsequent explicit D2 assignment; FAW10 / D3 is accepted under its bounded synthetic software contract; FAW11 / D4 comparative methods remain unqualified. Original worker history and the direct completion
authority are retained in the D0 receipts. The implementation has distinct CLI/server admission and
phase-dependent probe receipts, checked optional/native output, typed autonomy,
evidence, retrieval, benchmark, privacy, panel and evaluator contracts, and
reviewed package/test APIs. Preserve early rejection, oversized-stream hash
withholding, timeout/launch-failure states, repeated pin checks and single-use
observation witnesses. Checked container shapes alone do not validate domain
values. Current engineering source revalidation does not revise historical
study declarations or revive consumed protocols. The next
staged capability programme maps into existing CAW02/04/08/10/20 rather than
creating duplicate implementation counters. FAW08–10, model/modality work and
Rust remain outside the completed D0 increment. Model/hardware/data-dependent
leaves may wait while software work continues. No elapsed research-time promise
is inferred from coding-agent speed.

Revert individual implementation commits or disable an optional adapter; preserve original datasets, receipts, negative results and prior release artifacts. Tightened disclosure behaviour must never be rolled back merely to make an unauthorised export succeed.

## Timeline refinement — 1 December 2026 UTC

- [x] FAW08–11 / CAW02/04/08/10: implement the bounded source-linked narrative adapter and development-only fixtures under the [timeline study](../../research/cognitive-autopsy/timeline-study.md); preserve D0–D3 schemas and explicit abstentions.
- [x] FAW11 / CAW01/03/05–07/12/22: reconcile labelled data and exact local model candidates, specify matched hosted frontier comparison arms, and preserve unexecuted qualification gates.
- [x] FAW18 / Track 14: source current documents and implement offline source-observation comparison; weekly public search is acquisition, not applicability acceptance.

These bounded code and planning tasks are delivered in [PR #225](https://github.com/edithatogo/rcagent/pull/225), whose receiving record carries the final integration checks. They refine existing work packages. Checkpoint B, device measurements,
model execution and clinical validation remain open until separate receipts.

## Blood-gas thermal slips — 2 December 2026

- [x] Bounded synthetic blood-gas software increment within FAW08–10 / FAW12 and Track 12 CAW02/04/08/10: implementation under the [ADR](../../../docs/adr/blood-gas-adapter.md) and engineering validation are complete. [PR #233](https://github.com/edithatogo/rcagent/pull/233) records delivery, the final receiving head and postmerge checks. The [original receipt](./blood-gas-20261202.md) preserves local failures; the [hosted continuation](./blood-gas-hosted-20261202.md) retains the first Windows fixture failure and its repair. The [13 December receiving update](./blood-gas-repair-20261213.md) records nine successful Quality jobs, passing conformance, four validated coverage databases and explicit user instruction to merge. Real-data access, clinical qualification, broad vendor-layout support and full D3 admission remain open.

This is a bounded modality increment within existing work packages. It does
not revise earlier D0–D3 acceptance, other modality owners or Checkpoint B.

The [13 December repair](./blood-gas-repair-20261213.md) reconciles current master,
fixes the newer shared-schema race and quality/coverage failures, and preserves
the five original review-thread dispositions. The focused selection passes 239
tests; the local full gate retains 52 socket-permission failures among 5,073
passes. Current hosted acceptance remains bound to PR #233's actual head.
Offline security has no completed scan and retains its existing infrastructure
dependency; earlier successful hosted results remain historical.

The user's 13 December instruction to complete and merge supersedes the earlier
draft receiving hold. The active ruleset requires an up-to-date branch and four
successful check contexts; Offline AI is not in that required set. The receiving
update incorporates the already-tested master, retains the security dependency
without claiming a scan, and records actual merge/postmerge observations on
PR #233. The completed checkbox applies only to this bounded software increment;
FAW12's broader modality qualification and Checkpoint B remain open.

### Blood-gas continuation — 13 December 2026

- [x] FAW08–10 / FAW12: implement physical evidence-bundle verification, explicit
  PNG/PDF page/crop lineage and a frozen 14-case actual-OCR development evaluation
  under the [continuation ADR](../../../docs/adr/blood-gas-packets-and-evaluation.md).
  Reuse the accepted page reader and existing receipt/clock/arithmetic contracts.
  Keep every execution and failure in the measurement denominator. Clinical
  qualification, automatic segmentation and D3 numeric admission stay open.
  The [source observation](./blood-gas-packets-20261213.md) records 343 focused
  passes, the complete frozen OCR measurement and its clock/recognition limits,
  independent artifact replay and the preserved 52 local socket failures.
  Hosted receiving and actual merge belong to the linked PR record; this
  checkbox does not establish clinical or manufacturer-layout qualification.

### Blood-gas clock review — 13 December 2026

- [x] FAW08–10 / FAW12 source/development evidence: add the separately versioned, opt-in clock-review
  envelope under the [clock-review ADR](../../../docs/adr/blood-gas-clock-review.md)
  and [bounded context](../../context-packs/blood-gas-clock-review.md). Freeze
  literal controlled cases and a paired replay manifest before implementation;
  preserve original receipts and all existing confidence/calibration gates.
  Record every retained case, including blank unavailability, without rerunning
  OCR or changing historical scores. The [delivery record](./blood-gas-clock-review-20261213.md)
  retains both runs, the serialization-only correction, 537 passing focused
  tests and 52 unchanged local socket-permission failures. Independent agent
  source/output review passes. [PR #268](https://github.com/edithatogo/rcagent/pull/268)
  owns actual final-head hosted validation, normal merge and observed receiving
  checks; this source checkbox does not establish their success or qualify
  clinical clocks, manufacturer layouts or D3 admission.

The preceding document/evaluation increment is received at
`937e721ea13be4d77ba112c282bc98548feec79d`, with the exact qualified tree
`e7e1f3cc94d1c8263da0c1611275be01186acb23`. Its [receiving record](https://github.com/edithatogo/rcagent/pull/267)
preserves the profiling cancellation and targeted PR retry, followed by all
nine successful first-attempt postmerge Quality jobs and 19 successful executed
postmerge checks. Queued Offline AI remains separately unexecuted.

## Paper observation chart increment — 2 December 2026

- [~] D0–D5 / Track 14 DR-17: implement and validate the optional deterministic
  [observation-chart adapter](../../../adapters/obs_chart_evidence/README.md)
  against an original synthetic colour grid. Preserve the historical Q-ADDS
  profile, SAGO non-additivity, source-region provenance and explicit gaps.
  The [bounded receiving record](../../reconciliation/20261202-obs-chart.md)
  owns actual verification and limitations; this does not close FAW12/D5 or
  clinical qualification.

### Codecov hosted scan follow-up — 18 December 2026

- [x] Preserve PR #285's initial hosted SAST failure and reproduce the single
  finding with the verified pinned engine. Replace manual Git-identity hashing
  with direct recorded-blob byte comparison; retain all security and coverage
  gates. The actual focused successor suite passes 122 tests and the scan
  covers 100 tool files with zero findings/errors.
- [ ] Complete successor three-role source review and supported hosted gates,
  then verify the actual single provider upload and exact receiving-master
  evidence before adding a qualified scope. See the
  [additive repair record](./codecov-publication-20261218.md#hosted-scan-follow-up--18-december-2026).

### Codecov Windows path qualification — 18 December 2026

- [x] Preserve the actual hosted Windows failure and unavailable raw-artifact
  limit; reproduce the path-inventory rejection using the pinned supplier's
  Windows path operations. Admit only unambiguous native relative names before
  the unchanged Git/source/database validation. The focused 132-test suite
  passes the existing 90% coverage floor; no native gate or platform is skipped.
- [ ] Complete the fresh three-role successor review and actual hosted Windows
  and full native checks, then obtain exact provider and receiving-master
  qualification. The local Windows-shaped fixture is an emulation, not a
  substitute for that supported-host result. See the
  [bounded evidence update](./codecov-publication-20261218.md#windows-report-path-follow-up--18-december-2026).


## Frontier composition continuation — 20 December 2026

Source: `fa877b2191305cbd3e89cf0ee19635f4575652f3`; issue #125.
[Implementation/qualification reconciliation](./implementation-20261220.md) and
[bounded contract](./composition-contract-20261220.md) own the exact scope.
The original Checkpoint B and FAW work-package boxes above remain scientific
qualification tasks; the following boxes concern reviewed software only.

- [x] Checkpoint B software: preserve a separate-author 25-case D0–D3 literal
  oracle and replay all cases with precision/recall/useful-abstention and
  execution-failure denominators. Preserve property/metamorphic evidence.
- [x] FAW11–12 boundary replay: exercise existing D4/D5, document and modality
  contracts without promoting optional extraction/device capabilities.
- [x] FAW13 software: reuse the native Track 20 scorer for four matched declared
  arms, complete generator-error accounting and versioned qualification cards.
- [x] FAW14 / FAW16 software: implement bounded exact-account composition,
  opposing retrieval, persistent critical obligations, final replay and scoped
  claim/clock/relation withdrawal propagation with unaffected-output retention.
- [x] FAW15 application controls: execute six passive synthetic canary checks.
  This does not close isolated-host or physical-erasure qualification.
- [x] FAW17–18 interfaces: emit reference-free inputs, full-denominator material
  slot/omission metrics and reproducible rejection/threshold records.
- [x] FAW21–23 interfaces: preserve uncertain process views; bound missingness
  questions and native action-effectiveness handoffs; withhold transferred
  replication, causal and clinical claims.
- [x] Complete three-role source review and repair its seven distinct findings.
  Preserve same-model reviewer limitations and earlier failed observations.
- [x] Assess FAW20 using the existing workload and a labelled short diagnostic.
  No new Rust migration is justified without matched benefit/parity evidence.
- [ ] Complete exact-head full native/hosted receiving, integration and any
  ordinary protected merge through the separately owned receiving lane.
- [ ] Obtain empirical holdout/model/modality evidence, real isolated-host
  controls, authorised workflow studies, longitudinal recurrence/effectiveness
  observations and qualified cross-condition replication. Adaptation remains
  conditional on error analysis and a strongest untuned comparison.
