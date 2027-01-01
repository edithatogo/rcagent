# Delivery plan

## Continuous execution contract

Continue automatically across ready tasks, review and bounded rework; do not ask
for routine approval. A recommendation must identify evidence, remaining scope
and the safe default. Pause only an affected phase for an actual missing input
or reserved authority; preserve independent ready work. Existing track owners
retain scientific, clinical, policy and operational authority.

## Work packages

- [x] TC01: Register ownership and frozen-manifest/attempt accounting contract.
- [x] TC02: Implement and review the bounded reference-free input and labelled-slot scorer.
- [~] TC03: Admit selected HDC/clinical temporal sources, labels and family splits.
- [~] TC04: Execute rules/classical and qualified encoder/local arms with complete ledgers.
  **Bounded deterministic ledger aggregator added:** `summarise_timeline_receipts()` in `tools/timeline_ledger_summary.py` (`tests/test_timeline_ledger_summary.py`, kept separate from frozen `tools/timeline_comparison.py` and `tools/timeline_execution.py`) replay-verifies `timeline-comparison-receipt-1.0` receipt fingerprints, rejects duplicate receipts, tampered or unqualified-flag-flipped fields, and inconsistent arm/state denominators, aggregates all five `STATES` across receipts and arms in permutation-invariant order, preserves `model_executed: false` and `clinical_qualification: "none"`, and emits a deterministic SHA-256 `summary_fingerprint`. Synthetic software tests only; empirical/encoder/local/clinical qualification remains open (`TC04` stays `[~]`).
- [ ] TC05: Execute matched frontier substitutions and separate whole-system ablations.
- [~] TC06: Analyse calibration, critical errors, correction time/resources and adaptation value.

## Receiving and review

The [13 December empirical pilot](../../reconciliation/20261213-timeline-empirical-pilot.md)
adds a train-only source-bound clock selector, an actual TF-IDF/logistic fit,
untuned GLiNER2.5 inference and a separate public MAVEN-ERE temporal relation
experiment. Four clock methods retain all 48 case/arm attempts: classical
recovers 22 of 29 known clocks with one unknown overclaim; GLiNER recovers 27
with three unknown overclaims. The fixture is visible authored development,
with shared wording and fixed-hour confounding; no component is promoted.
The separately frozen Qwen3.5-0.8B generator extension retains four initial
native-load failures and a separately reviewed native-identity repair. All twelve
repaired cases return tokens: four valid responses recover 12 of 29 known slots,
while eight are invalid. All seven unknown targets fall in invalid cases, so
zero scored overclaims does not establish safe abstention. The combined ledger
retains 72 rows across six arms, reusing the original 48 rows without new fits or
extractor calls. No prompt, model or decoding change followed generated scores.

MAVEN-ERE supplies a scoped first-128-train/first-32-validation admission,
66,297 training and 12,571 validation positive relation pairs. Gold endpoints,
orientation and spans are supplied. The fixed classifier improves six-class
macro F1 over majority while losing accuracy, Brier and log loss. Complete
confusion, paired document analysis and negative findings are retained in
[the public-data receipt](../../../evaluation/results/temporal-data-review-20261213/README.md).
This advances general-domain development without closing TC03's clinical input
gap. TC06 is partial for error/resource analysis and descriptive calibration
metrics; acceptable-risk calibration and reviewer correction time remain open.

TC05 still needs an available approved frontier execution endpoint and a pinned
model/configuration. Keep model-visible source/query evidence identical, retain
raw requests/responses and failures, and score against the same independent
references. No frontier call or provider-generated answer is claimed here.

### Earlier engineering checkpoint

The [13 December follow-up](../../reconciliation/20261213-document-timeline.md)
adds reusable attempt/timing engineering and preserves every exercised child
outcome. It does not add a learned temporal arm or relabel document-layout gold
as timeline references. TC04 remains partial on the received 28-attempt rules /
control experiment; no additional timeline attempts were run in this increment.

TC03's HDC metadata recheck found the same aggregate/index repository revision
and no selected case-text/temporal annotation bundle. The missing input is the
location and exact version of that intended bundle, not renewed ethics approval.
Once supplied, retain event/time/actor/assertion/availability provenance and
case-family splits before matched local/frontier comparisons. MIMIC GitHub code
does not confer access to credentialed records or clinical temporal gold.

The 2 December bounded increment executed the existing narrative-linkage parser and an
abstention control through the received comparison seam. New literal references
are frozen before the bridge; producer views omit labels. Existing event-kind
classification arms do not answer temporal slots and are not relabelled as
timeline baselines. This visible-development sub-increment leaves external data
admission, learned temporal extraction and local/frontier comparison open. The source increment is received through PR #235; the timeline lane
supplied its execution bridge, focused tests and fixture.

The [execution receipt](../../reconciliation/20261202-execution-followup.md)
records 28 actual attempts, including the parser's real budget failure, and the
known/unknown denominators. The deterministic sub-increment is implemented and
reviewed; current native receiving is recorded separately. Learned temporal
baselines, qualified encoder/local arms and empirical data remain in TC04.

TC01–TC02 received in [PR #228](https://github.com/edithatogo/rcagent/pull/228),
merge `08a8c2666fec85ad160daa01c1586afa8f38737e`, after exact-head required checks
and independent agent review. Later empirical packages remain open.

Use the [first adapter receipt](../../reconciliation/20261202-document-timeline.md),
exact source/fixture identities, meaningful tests and agent review. A completed
registration or synthetic implementation does not complete model/device/data or
clinical qualification. Record actual native merge state separately from tests.

The execution follow-up received in [PR #235](https://github.com/edithatogo/rcagent/pull/235),
merge `745cae447512b3121cbe7c66b181d6f03ac19b75`, after the final source head
passed Quality, official conformance, the platform/combined coverage and mutation
gates, Codecov patch coverage, and applicable privacy/security checks. Its
[receiving record](../../reconciliation/20261202-execution-followup.md) preserves
local failures, intermediate patch-gate failure and empirical limits. The source
feature branch and clean implementation worktrees have been pruned.

## 14 December 2026 — reuse and robustness follow-up

The [shared Rust policy increment](../../reconciliation/20261214-neurosymbolic-reuse.md)
belongs to DM02 and does not retrofit the learned timeline experiments or alter
their receipts. Track 20 retains the source-bound event/time/availability
contract and the existing rules/encoder/generative comparison. Unknown,
negative, unavailable and conflicting evidence remain distinguishable; all
unknown overclaims and invalid generated cases remain in their denominators.

Keep Python `graphlib` for the present DAG check and the small audited temporal
domain rules. Add a maintained solver only if a specified interval/partial-order
case exceeds those rules and exact-revision tests show improved handling of
inconsistency, incomplete time and solver `unknown`. Prefer a qualified Rust
adapter for new reusable deterministic work; retained Python packages must have
a concrete model/data integration role. A future shared-gate consumer requires
its own source/view binding and parity receipt before joining the matched
experiment. No new model call, metric or component admission is recorded here.

### Prospective known-at and effective-time reasoning

A future bounded temporal challenger must distinguish when an event is said to
have occurred from when its evidence became available. Test a late-arriving
correction that changes a retrospective timeline without rewriting the earlier
decision-time packet; source retraction; overlapping and uncertain intervals;
an absent timestamp versus an explicit negative; two conflicting source clocks;
and expiration followed by insertion. Preserve case/view/source and both time
axes in every derived claim and proof receipt. Measure stale conclusions,
future-information leakage and unknown overclaims against the current rules.

Use existing `graphlib` and domain validators for the present cases. If scoped
relational updates become necessary, compare a Boolean Lemmalog challenger;
select Kolibrie core instead only for an actual RDF/window requirement. Its
window API alone does not implement this application's bitemporal contract.
Retraction, proof completeness and unsupported-mode behavior must pass the
same frozen fixtures before any matched learned comparison. This remains
source-inspected planning under Track 12/13/20, not a new native experiment.

## Scoped decision-view explanation continuation

- [x] Add a read-only explanation to the existing D3 recipient/cutoff replay path,
  showing only visible source-version and clock bindings.
- [x] Verify replay binding, future/revision noninterference and generic absent-view
  responses with synthetic tests; preserve the existing packet and filtering rules.
- [ ] Record supported hosted qualification and consumer receiving evidence.

The [shared context pack](../../context-packs/dm02-explanations.md) coordinates
this small read API with DM02 explanations. It does not add a temporal engine,
broaden a recipient view, or qualify a learned/clinical timeline capability.

## 20 December 2026 — source admission and reproducible analysis

The [follow-through receipt](../../reconciliation/20261220-timeline-comparison.md)
adds an exact-revision CS1 audit and frozen-output reporting layer. The public
synthetic source contributes 23,120 audited rows and a preselected four-family,
2,040-row training development slice. Cross-partition family/premise/input
checks pass; 99 duplicate input rows remain counted. Shared generation and absent
clinical documentation/recipient labels remain explicit limits.

The six-arm clock ledger, authored and observed-neural D3 comparisons, MAVEN
gold-endpoint task and Track 19 ingestion ablation remain separate. Family-weighted
uncertainty is reproducible, with null intervals for one-family studies. Failed,
invalid, abstained and timed-out attempts and missing resources remain visible.
No model call, fit, dependency or reasoner is added; consumed studies and PR #289
are unchanged.

TC03 is partial for public synthetic admission; clinical input remains open.
TC04/TC06 retain empirical limits. TC05 still lacks an approved no-cost endpoint
and configuration. Material-error and correction-burden adjudication, explicit
source retraction and held-out clinical acceptance remain unavailable. Other
agents own integration, merging and branch pruning.

- Software/contract increment (TC06/#227): `summarise_resources_by_arm()` in `tools/timeline_resource_summary.py` groups supplied resource observations by `arm_id` with global `measurement_id` uniqueness, single-scope enforcement, unsummed peak RSS, complete failure-state denominators, permutation invariance, and a deterministic `summary_fingerprint`. Synthetic software tests only; empirical/device/clinical qualification remains open (`TC06` stays `[~]`).
