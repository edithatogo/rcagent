# Incident timeline development and comparison

## Ownership and observed starting point

This is a refinement of Track 12 CS03 / CAW01–12 and CAW20–23, with Track 13
FAW08–11 owning shared assurance, Track 14 policy applicability, Track 17 native
decision interfaces and Track 18 timeline presentation (#171). It creates no
second programme, model runtime, source corpus or clinical system of record.
The 1 December 2026 UTC reconciliation starts at master
`f9fd8e997d75fe2731326bee214fae402144de67`.

D1 extracts lexical observations. D2 assembles caller-declared event/clock
bindings and partial order. D3 projects recipient/cutoff views. The merged B1
comparison in PR #160 executes regex, ConText-style rules and a fixed sparse
perceptron on synthetic event-kind labels; it does not execute a language model
or demonstrate narrative-to-timeline extraction. Keep those bounded results.

The immediate project-owned gap is a thin narrative linkage adapter and its
independent reference fixtures. Reuse D0 evidence spans and D2 clock/graph
validation. A controlled synthetic grammar can establish engineering behaviour;
it cannot establish broad clinical language competence. Unknown clauses and
unsupported clock relations remain visible abstentions.

## Standards and practical requirements

The [timeline process Q&A](./timeline-process-qa.md) preserves the 2 December
answers on conceptual steps and warranted/unwarranted variation, and prepares
the data-source question. It is methodological context, not a protocol change.

The canonical [source register](../death-review/sources.json) carries issuer,
jurisdiction, edition, access, currentness, uncertainty and source fingerprints.
Policy requirements and technical conventions are different evidence classes.

| Source | Requirement or method implication | Limit |
|---|---|---|
| QLD QH-HSD-032; QH-HSDGDL-032-2 | Preserve factual description, contributing factors and recommendations as distinguishable material; record applicable policy edition | Guideline header/footer effective-date conflict remains; jurisdiction and local process determine applicability |
| NSW PD2026_036, Appendices E/F | Construct detailed incident chronology before system-factor analysis | Current directive replaces PD2020_047; preserve historical incident-time editions |
| NSW Incident Analysis Toolkit, October 2020 | Record what happened, time and source; compare expected practice separately | Currently linked older methodology, not the authority for new reporting deadlines |
| ACSQHC incident-management guidance | Gather known facts, gaps and perspectives before synthesis | National guidance does not replace state or local requirements |
| NZ national policy 2023, updated February 2024; user guide June 2025 | Preserve consumer/whānau perspectives, work as done and system learning | Current NZ framework is not automatically applicable in Australia |
| NHS England PSIRF standards/toolkit | Timeline mapping and systems-based learning methods | Current listing identified; direct access restrictions and uninspected worksheet contents remain explicit |
| [ISO 24617-1:2012](https://www.iso.org/standard/37331.html) | Use explicit event/time/relation concepts when mapping annotations | Public catalogue/abstract reviewed; no claim of full paid-standard conformance |
| [FHIR R5 Provenance](https://hl7.org/fhir/R5/provenance.html) / [AuditEvent](https://hl7.org/fhir/R5/auditevent.html) | Keep source generation/provenance distinct from access/activity evidence | Neither establishes that a clinician read, understood or acted on information |

For every asserted event, retain immutable source/version/hash and exact UTF-8
span; actor, subject and reporter are distinct. Preserve assertion status
(affirmed, negated, planned, uncertain), conflicts and amendments. A planned
action is not an occurrence. An absent record does not prove that nothing
happened. Similar wording does not prove two accounts are independent or refer
to the same occurrence.

Record event time, recording time and recipient-specific availability separately.
Use explicit timezone/offset and precision; retain relative anchors and ambiguous
dates rather than infer a host timezone. Distinguish uncertainty about a point
event from its duration. Preserve a partial order and contradictory constraints;
the display's total sorting order adds no evidence and chronology adds no causal
claim. Retrospective reconstruction may use later accounts, while a decision-time
view must exclude evidence not available to that recipient at the cutoff.

## Reference data and split contract

Extend [component-datasets.json](./component-datasets.json) and
[dataset-citations.md](./dataset-citations.md); do not duplicate admissions.

1. Start with separately specified synthetic source text and literal reference
   labels. Freeze fixture bytes before implementing the producer. Cover delayed
   documentation, late results, actor/recipient differences, negation, plans,
   repeated events, uncertain time, conflicts and unsupported clauses. These
   visible fixtures are development regression evidence, not a held-out study.
2. Select THYME and/or i2b2 2012 for clinical temporal extraction after exact
   approved access and payload/annotation manifests. Do not score unannotated
   pathology relations as negatives or turn document time into availability.
3. Select one news-domain temporal family (MATRES or TimeBank-Dense) to test
   transfer after exact rights/payload admission. MATRES onset ordering and
   TimeML interval relations have different label semantics.
4. Obtain the selected HDC edition and annotation provenance through CAW01.
   The observed Hub mirror exposes coronial indexes/aggregates, not a verified
   incident-timeline gold set. Existing HDC ethics remains confirmed; it does
   not manufacture missing temporal labels.
5. MIMIC-IV/Note and selected extensions are optional clinical transfer sources.
   MIT-LCP/mimic-code is MIT-licensed code, not data permission or timeline truth.
   Patient-specific shifts and removed audit trails limit calendar/availability
   claims. DiReCT/SDBench retain their separate diagnostic targets.

Group all variants by root scenario, patient or HDC related-report family before
splitting. Retain the template, style and generator-family holdouts required by
[controlled-experiments.md](./controlled-experiments.md), including deterministic
template controls; a scenario split alone does not test generator/style transfer. Deduplicate TimeBank/MATRES/TempEval shared documents across datasets;
MIMIC derivatives inherit parent subject/encounter splits. Report raw counts and
independent family counts separately. Learning curves use only training families;
development selects features/models; calibration freezes thresholds; a sealed
test is consumed once. External annotations may contain errors: preserve their
provenance and adjudication separately from predictions or teacher labels.

## Matched method arms

| Arm | Implementation to compare | Distinct question |
|---|---|---|
| T-R | Bounded regex, date rules and explicit linkage | What can reproducible rules recover and when do they abstain? |
| T-C | ConText-style scope, TF-IDF and regularised linear/CRF features | Does supervised classical NLP improve extraction/status/linking? |
| T-E | Compact general and matched medical encoder | Does domain adaptation improve this labelled task under equal training access? |
| T-L | Untuned local language finalist | Does constrained language inference add useful supported coverage? |
| T-H | T-L plus lexical/embedding retrieval, reranking and optional calibrated router | Which component earns its memory/latency and reduces material error? |
| T-F1 / T-F2 | One or two admitted frontier hosted model snapshots | What quality/resource gap remains under matched evidence and budgets? |
| T-A | Conditional local adaptation of the best untuned base | Does training improve a persistent residual error on untouched families? |

T-F identifiers deliberately avoid the existing F0/F1 fine-tuning identifiers.
Freeze hosted provider/model snapshot, prompt, date, tool/retrieval access,
temperature, reasoning/output budgets and price basis before execution. Primary
comparison gives identical permitted source text and output schema to all arms;
native context/runtime settings remain truthful. A secondary equal-cost or
equal-wall-time comparison answers a different question. No hosted call receives
restricted material without its existing data/egress authority. Synthetic/public
inputs can establish harness mechanics but not clinical superiority.

The primary model comparison is a paired common-harness generator substitution:
replace only the admitted local generator with each frontier snapshot. Freeze
retrieval and candidate evidence, prompts where compatible, deterministic
validation, retry/repair budgets and the scored attempt denominator. Record any
provider-specific prompt/decoding adaptation. Report comparisons between complete
T-H systems and other architectures separately; their gains cannot be attributed
to model locality alone. Keep failed calls, invalid outputs and abstentions in
the predeclared denominator for both comparisons.

Use [timeline-model-candidates.json](./timeline-model-candidates.json) for current
local identities and [model-selection.md](./model-selection.md) for qualification
order. The shared runtime owns installed/supported state. Exact weight hashes,
tokenizer/template, runtime/build, quantisation, context, device and task receipt
are mandatory before a supported claim. API-only decision models are not local
models. No inference or model qualification is claimed by this document.

Clustering proposes near-duplicate/coreference candidates with an explicit
distance/cannot-link rule; it cannot merge contrary accounts automatically.
Embeddings retrieve, rerankers order candidates, classifiers supply calibrated
decisions, generators propose structured assertions, and deterministic source
and temporal validators remain authoritative for their limited checks. A critic
must beat the best single model on supported coverage and error; agreement alone
does not show independence. Train/calibrate only on permitted family partitions.

## Evaluation and acceptance

Evaluate three separable conditions: (a) oracle event/clock bindings into D2;
(b) narrative extraction/linkage against reference annotations; (c) the composed
end-to-end timeline. Otherwise a parser's upstream mistake can be incorrectly
attributed to chronology inference, or oracle inputs can conceal extraction loss.

Report exact/overlap event-span precision and recall; assertion/actor/recipient
accuracy; clock role and normalisation; interval/relative-anchor error; false
event merges and duplicate retention; direct temporal-link and closure-aware
scores; contradictions, cycle rates and uncertainty/abstention. Keep supported
critical-event recall and case-level material errors alongside these metrics.
Do not reward an all-abstaining system or inflate transitive closure with easy
pairs. Bootstrap paired differences by independent case family and retain every
eligible attempt, failure, timeout and excluded annotation reason.

Predeclare useful-coverage and severe-error margins after the development pilot,
before test unblinding; this plan does not invent clinically validated thresholds.
Report reviewer correction time, p50/p95 latency, cold load, peak RSS/VRAM,
context truncation, tokens and costs on the actual device. Standard GitHub Actions
supports deterministic CPU CI; optional bounded encoder tests and laptop model
runs have separate resource receipts. A full checkpoint or training run is not
assumed to fit a standard hosted runner.

Fine-tuning is conditional on a reproducible learnable error after rules, source
preparation, retrieval, prompt and decoding fixes. Prefer task-head calibration
or a small adapter before PEFT/LoRA; compare with the strongest untuned arm.
Preserve negative results, catastrophic omissions, out-of-domain performance,
memorisation checks and training cost. Teacher labels are proposals requiring
source audit. Do not use model-generated rationales as clinical ground truth.

## Policy source maintenance

The scheduled public-source watch checks official indexes and known document
URLs weekly. SearchRight is the intended search-plan/audit route only when its
exact live provider/runtime is admitted. At observed SearchRight revision
`444c5199c0887c0259fe47c3d2545b5c6b877d6d`, the facade rejects live/network
execution; no local executable or callable service was available in this review.
Use the explicitly identified public web-search/fetch fallback meanwhile. A
saved SearchRight plan is not an executed search.

The small offline `tools.policy_watch` adapter compares two versions of the
existing source register. It reports new/missing/changed/unavailable/stale source
observations and never accepts applicability. Example:

```bash
uv run --no-sync python -m tools.policy_watch previous-sources.json current-sources.json \
  --now 2026-12-01T14:00:00+00:00
```

Preserve each attempted query/provider, canonical URL, selected edition, retrieval
time, source byte hash where available, text-access status and failure. Content
hashes can change for presentational reasons; identical cached observations do
not prove currentness. Review actual changes before updating mappings, tests or
operational policy. Keep historical incident-time editions and invalidate only
the affected derived rule/index/qualification. Public source availability does
not grant blanket redistribution rights.

## Delivery sequence and remaining gates

| Existing owner | Concrete next receipt |
|---|---|
| CAW01/03 | Selected HDC/temporal annotation manifest, rights/access, family splits |
| CAW02/04/08 + FAW08/09 | Frozen synthetic linkage fixtures, adapter, exact source/clock tests |
| CAW05/06/10 + FAW11 | Classical/encoder and chronology-component runs with complete denominators |
| CAW07/09/20/21 + DM03/04/08 | Qualified local/native-decision arms, retrieval/verification ablations and calibration |
| CAW12/22 + FAW11 | Matched local/frontier and availability/outcome controls with paired analysis |
| CAW23 | Conditional adaptation only after its prospective decision rule |
| Track 14 + FAW18 | Source-watch observations, reviewed policy differences and affected-rule handoff |
| Track 18 #171 | Render only supported chronology, uncertainty, provenance and contradictory accounts |

Code, fixtures and source registers can be delivered while empirical, device,
clinical and operational qualification remain open. Record actual tests and
receiving commits in the delivery receipt. Revert a bounded adapter or registry
update without rewriting earlier D0–D5 results or consumed study protocols.

## Delivery tracks added on 2 December 2026

[Track 19](../../tracks/document-evidence_20261202/index.md) implements the
source/page/derived-text seam and document qualification; [Track 20](../../tracks/timeline-comparison_20261202/index.md)
implements frozen-reference and complete-attempt scoring/execution. These are
bounded delivery scopes under this study and Track 13 assurance. The initial
labelled-slot score does not replace span/temporal/clinical metrics above.
See [document-model roles and evaluation](./document-models.md). Plain-text arms
remain independent of optional document conversion and visual retrieval.

## Empirical development checkpoint — 13 December 2026

The [current reconciliation](../../reconciliation/20261213-timeline-empirical-pilot.md)
records actual train-only clock classification, untuned GLiNER extraction,
compact Qwen generation with initial failures and invalid responses retained,
paired native/Docling downstream analysis and a labelled public MAVEN-ERE
relation-typing experiment. These implement parts of CAW05/06/10 and DE06/TC06
without clinical or unseen-test admission. Exact models, runtime sources,
references and outcomes are retained in separate bundles. The synthetic
clock study's unknown overclaims and fixed-hour confounding, and the public
classifier's lower accuracy than majority, remain explicit negative findings.

The next refinement should first use separately frozen, counterbalanced clock
values and wording, unrelated-date distractors, conflicting accounts and
recipient-specific availability. Do not tune thresholds on the consumed twelve
scoring cases or treat the 09:00/10:00/11:00 pattern as learnt semantics. Fit
calibration or adaptation only on declared training/calibration families, retain
a separate evaluation set and compare error cost and coverage against the
unchanged rules and abstention controls. Medical labels, decision routing,
embeddings, reranking and clustering retain their own task contracts; adding a
model type does not itself improve chronology or evidence support.

HDC case-text/annotation inputs and an available approved frontier endpoint
remain the two data/execution inputs for the intended matched clinical study.
Existing ethics authority persists. The public temporal slice and invented
source views permit useful development while those inputs are absent; neither
substitutes for the clinical family split, historical policy edition or actual
recipient-availability evidence.
