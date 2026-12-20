# Frozen timeline comparison reanalysis — 20 December 2026

This increment adds a tested standard-library analysis layer over existing
observations. It makes **zero model calls and zero new statistical fits**.
Original studies, failures and model identities remain unchanged. This is
post-hoc development evidence: original results were visible before the new
analysis plan was frozen.

[observed/comparison.json](observed/comparison.json) contains the complete report.
[observed/receipt.json](observed/receipt.json) binds 25 input/code identities,
the plan, recipe and output. All three original comparator fingerprints reproduce
exactly. Historical execution authenticity remains grounded in the original
receipts; this increment reproduces scoring and analysis.

## Distinct questions and denominators

| Question | Evidence | Retained units | Limit |
|---|---|---|---|
| Narrative clock extraction with supplied witnesses | Rules/control, classical, GLiNER and both local-generator plans | 12 cases × 6 arms = 72 rows; 29 known and 7 unknown slots per arm | One authored wording family; no event discovery |
| Oracle D3 reasoning and same-prediction verification | Track 12 authored observations | 14 cases × 3 derived arms = 42 rows | Injected predictions, not neural performance |
| Oracle D3 with observed neural output | Separately executed Track 12 neural study | 14 cases × 3 derived arms = 42 rows | 9 failed and 5 invalid candidate attempts |
| Gold-endpoint relation typing | Existing MAVEN-ERE fit/scores | 128 train / 32 validation documents; 66,297 / 12,571 positive pairs | Supplied endpoints, spans and orientation |
| Document ingestion followed by the same parser | Track 19 original/native/Docling outputs | 6 pages × 3 conditions = 18 rows | One authored style family |

The estimands are not pooled. The document pipeline does not qualify clinical
multi-document reconstruction. Existing comparators, D2/D3 and document interfaces
are reused; no reasoner, model runner, solver or runtime dependency is added.

The earlier [narrative-linkage execution](../timeline-execution-20261202/author-execution.json)
is retained as a separate historical result: 14 authored cases, 28 rules/control
attempts, 44 known and 40 unknown actor/assertion/time/order slots per arm. Rules
recover 39/44 known slots with zero unknown overclaims, retaining 11 completed,
two abstained and one real parser-budget failure. That receipt's 13 authored
group IDs do not demonstrate independent source families. This earlier run was
not restarted or pooled with the later supplied-clock experiment.

## Clock extraction

| Arm | Correct / 29 known | Useful coverage | Overclaims / 7 unknown | Admitted case states |
|---|---:|---:|---:|---|
| Linkage rules | 9 | 31.0% | 0 | 3 completed, 9 abstained |
| Abstain control | 0 | 0.0% | 0 | 12 abstained |
| TF-IDF/logistic | 22 | 75.9% | 1 | 9 completed, 3 abstained |
| GLiNER2.5 small | 27 | 93.1% | 3 | 12 completed |
| Initial Qwen3.5-0.8B | 0 | 0.0% | 0 | 12 failed |
| Repaired native Qwen | 12 | 41.4% | 0 | 4 completed, 8 invalid |

Useful coverage is correct supplied known slots divided by all eligible known
slots, not discovered-event recall. Every unknown slot in the repaired generator
arm is in an invalid attempt. Its zero admitted overclaims is no evidence of safe
abstention. Zero claims from a failed plan is also not a safety success. Resource
tables use worker outcomes; the table above uses separate scorer admission states.

## Same predictions and symbolic checking

The **authored** candidate has four correct known answers, four incorrect known
answers and one claim on an unknown reference. Existing D2/D3 checking keeps all
four correct answers and withholds the five unsupported answers. False order
claims fall from five to zero; useful coverage remains 4/13 (30.8%). No prediction
is repaired, replaced or regenerated. Withholding an order on an inconsistent
case does not itself classify the inconsistency.

The **actually executed neural study** has nine pre-load failures and five invalid
generations. Both candidate and checked candidate have zero admitted correct
answers. There is no valid learned claim from which to estimate verifier benefit.
Rules answer 13/13 known queries on the visible authored fixture; that is not
clinical accuracy. All states and complete target denominators remain recorded.

Metrics count false orders, orders on unknown/inconsistent references and
correct/incorrect inconsistency classifications. They derive no new temporal
relation. Invalid outputs remain invalid without being interpreted as claims.

## MAVEN-ERE negative findings

| Metric | Source-order control | Majority prior | TF-IDF/logistic |
|---|---:|---:|---:|
| Full-candidate accuracy | 77.09% | 90.44% | 83.81% |
| Six-label macro F1 | 0.1470 | 0.1583 | 0.2245 |
| Covered fraction | 84.32% | 100% | 100% |
| Multiclass Brier | Not supplied | 0.1751 | 0.2320 |
| Log loss | Not supplied | 0.3545 | 0.4253 |
| Ten-bin ECE | Not supplied | 0.0197 | 0.0268 |

Macro F1 improves while accuracy, Brier, log loss and ECE worsen against majority.
Original confusion matrices, probability summaries and the 1,000-resample analysis
are retained unchanged. The separate post-hoc analysis uses 2,000 resamples and
seed 227.

Selected train/validation documents have zero exact overlap in document, row,
title or sentence hashes, with no duplicate values for those keys within the
32 validation documents. Shared topics, paraphrases and pretraining contamination
remain unmeasured. Majority-minus-logistic mean document accuracy is **+5.97
percentage points [0.90, 11.74]**; logistic-minus-source-order is **+14.81 points
[6.91, 23.15]**. These are conditional development intervals over document units,
not independent-topic or clinical estimates.

## Family uncertainty and document ablation

The API resamples declared root families, equally weights families, and averages
cases within families. Unknown-only cases remain counted with undefined metrics;
they are not replaced by zero. Seeded resampling and stable ordering support
replay. Fewer than two families with defined differences yields a null interval
and explicit reason.

The clock and both D3 fixtures each have one authored family, so their intervals
are unavailable. Track 19 has one document style. Its original/native/Docling
conditions each recover 23/23 known slots and abstain on 7/7 unknown slots, with
zero measured loss and no family interval. These results do not justify another
document model or temporal dependency.

## Resources and unavailable endpoints

| Existing run | Process samples | Largest process RSS | Case time median / p95 |
|---|---:|---:|---:|
| Clock classical | 1 | 149,741,568 bytes | 0.000324 / 0.000405 s |
| Clock GLiNER | 1 | 1,152,204,800 bytes | 0.0702 / 0.1074 s |
| Initial clock generator | 4 failed | 911,429,632 bytes | Missing for all 12 slots |
| Repaired clock generator | 4 completed | 2,658,029,568 bytes | 9.35 / 13.41 s, all 12 cases |
| Oracle neural | 3 failed, 2 completed | 2,283,941,888 bytes | 12.35 / 13.39 s for 5 invalid generations; 9 missing |

These are historical observations, not new repetitions or device qualification.
Process RSS is never summed or attributed to individual cases. Missing/invalid
measurements retain explicit counts. Integer byte/token extrema and degenerate
quantiles remain exact; interpolated quantiles are numerical summaries.

Material-error adjudication, observed reviewer correction burden, clinical risk
thresholds, frontier substitution and held-out clinical results remain null with
reasons. Unknown-overclaims are a limited unjustified-certainty indicator, not
semantic truth or calibrated probability. D2 source-version amendment is distinct
from explicit source retraction, which the consumed interface does not provide.
Occurrence, documentation and recipient-specific availability remain distinct;
missing annotations are never inferred from another clock.

## Reproduction

Use the locked repository environment and a **new** output path:

    PYTHONPATH=. uv run --no-sync python evaluation/results/timeline-analysis-20261220/analyse.py --output /tmp/rcagent-timeline-reanalysis

The recipe verifies frozen bytes before scoring, refuses existing output and
checks replayed comparator fingerprints. Tests exercise literal denominators,
failure retention, input drift, non-overwrite, numeric oracles, grouping,
permutation invariance and same-prediction checking. No acquisition or model
execution is required.

The first retained-report write exited 120 while the workspace was full, leaving
no result directory. This infrastructure failure is separate from model attempts.
The next completed write has a separate execution log and the receipt above.
TDD failures, the intermediate split-name integration failure and resource
precision review findings remain under [validation/](validation/). Full gate and
three-role review receipts are separate from scientific performance claims.

The [TC03 admission](../temporal-dataset-admission-20261220/README.md) supplies a
public synthetic development source and grouping audit. Clinical input and an
approved no-cost frontier endpoint remain separate requirements. PR #289 and its
frozen structured-decoding study are unchanged and were not restarted.

## Final engineering status

[PR #308](https://github.com/edithatogo/rcagent/pull/308) publishes the reviewed
increment. The [three-role panel](reviews/panel.json) accepts its bounded source
and evidence scope, with all findings resolved. The final focused run passes
**82 tests**, with **98.06% combined statement/branch coverage** across the two
new modules (dataset reader 100%; analysis 96.48%). This is focused engineering
coverage, not full-suite coverage or clinical validation.

All whole-repository static/governance gates and seven deterministic benchmark
cases progressed successfully to pytest. The corrected full command collected
7,105 tests, then terminated with exit 247 after 641.384 seconds at 89% progress.
Its partial log contains 34 failure markers across seven unchanged test files;
no final pass/failure totals or complete coverage were produced. The separate
AcciMap diagnostic identifies three Hypothesis deadline/timing failures; the
other failure causes and termination cause remain unestablished. No deadline,
test, exclusion or threshold was relaxed.

The [final engineering receipt](validation/summary.json) binds these observations,
the focused coverage and the losslessly compressed logs. Individual role reviews
remain unchanged; subsequent gate facts are recorded separately. The PR remains
a draft with complete repository and required hosted gates outstanding.
