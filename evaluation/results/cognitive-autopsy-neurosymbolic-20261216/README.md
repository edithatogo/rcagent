# Cognitive-autopsy inference and dataset increment — 16 December 2026

This increment makes a bounded comparison executable and records a public dataset
ingestion exercise. It belongs to Track 12 (CAW01–03/08/10/11/21), with existing
D2/D3 inference from Track 13 and comparison ownership shared with Track 20.
It does not complete the HDC study or qualify clinical interpretation.

## What the comparison does

`tools.cognitive_autopsy_comparison` accepts a frozen authored manifest and a
complete ledger of supplied predictions. `cognitive_autopsy_inputs` projects
recipient- and cutoff-scoped D3 evidence, visible relation assertions and opaque
pair queries. Reference answers, family labels and the whole-manifest digest stay
out of that projection. The same projection binds the candidate and checked
candidate arms. A stale view fingerprint is rejected.

`compare_cognitive_autopsy` reports three arms: existing deterministic temporal
rules, supplied candidates, and those same candidates checked against the rules.
It reuses D2 closure and D3 source filtering. It does not install a reasoner,
execute a neural model or silently replace rejected predictions with rule answers.
Reasoning receipts retain visible source spans, rule identities, the cutoff,
recipient, active constraints and the basis for uncertainty or inconsistency.
Source entitlement remains a caller declaration, not proof of actual receipt or
clinician comprehension. The producer receives structured source annotations;
this is not end-to-end extraction from unannotated clinical prose.

## Executed authored fixture

The frozen `manifest.json` contains 14 scenario slots from one authored template
family: ordered and reversed events, equal reported times, unknown time, a cycle,
transitive order, hidden outcome variants, a correction before and after its
availability cutoff, and supplied failure states. These are development fixtures,
not independent clinical cases or a held-out model test. `candidate-fixture.json`
contains deliberately injected answers and failures, not neural output.

| Arm | Correct determinate targets | Wrong determinate answers | Claims on unknown targets | Determinate-target coverage |
| --- | ---: | ---: | ---: | ---: |
| Existing rules | 13 / 13 | 0 | 0 / 1 | 13 / 13 |
| Authored candidates | 4 / 13 | 4 | 1 / 1 | 8 / 13 |
| Same candidates plus symbolic check | 4 / 13 | 0 | 0 / 1 | 4 / 13 |

The 13 determinate targets include one explicit inconsistency classification;
it is not a positive temporal-order claim. The verifier withheld five incorrect
or unsupported claims and retained four correct answers. It created no additional
correct answers. The drop in coverage is visible, and failed, timed-out, invalid
and abstained attempts remain in all 14 case denominators. No accuracy gain for
an actual model or independent clinical population follows from these fixtures.

The outcome-pair source view remained identical. The correction changed the
visible view only once its source version became available. The `observed-receiving/`
receipt binds the post-review execution to exact source hashes. Earlier unexecuted freezes and
the shared-source family rejection are preserved under `preflight/`: grouping
was corrected before the first candidate comparison, without changing source
text, expected relations or authored candidate predictions.

## MedEinst ingestion

The public synthetic training file was acquired at revision
`354f4b527e764a8f2bebea8f71be55e0a6966402`. Its 23,136,893 bytes hash to
`f3e8a72d321d9dff7b9d0fda5bf28bb5ecdf5705bfa0ba088acabb9ea1712de8`.
The immutable [dataset card](https://huggingface.co/datasets/zhui711/MedEinst/blob/354f4b527e764a8f2bebea8f71be55e0a6966402/README.md)
and [upstream project](https://github.com/zhui711/MedEinst) identify its synthetic
counterfactual diagnosis task and attribution requirements. Raw dataset records
are not committed here. The test file was not read.

| Check | Full training file | First 32 complete families |
| --- | ---: | ---: |
| Observed rows | 21,218 | 64 |
| Observed paired families | 10,609 | 32 |
| Identical input with conflicting reference diagnosis | 28 families | 0 |
| Identical-input groups shared across families | 9 groups / 10 families | 0 |
| Missing/duplicate conditions or demographic mismatch | 0 | 0 |

The card advertises 21,378 training rows / 10,689 pairs, which does not match this
pinned file. Both the discrepancy and the conflicting-label pairs are recorded
in `medeinst-ingestion.json`; no problematic family is silently discarded or
replaced. The first 32 complete families were selected in source order before
prediction-based filtering. Split independence has not been established.

The local adapter exports opaque record IDs with narrative, age and sex to a
producer directory. Family IDs, condition labels and reference diagnoses are
exported separately for scoring. Predictor IDs and ordering do not depend on
those reference fields. Each record needs an independent inference context;
separate files alone do not establish process isolation. The register admits
only this ingestion development slice. The full collection remains unadmitted,
and the exercise performs no diagnosis inference or model qualification.

## Reproduction

Run from the repository root. Each output directory must be new; commands refuse
to overwrite it. Keep dataset input and exported rows outside the checkout.

```sh
uv run --no-sync python -m evaluation.results.cognitive-autopsy-neurosymbolic-20261216.prepare --output /tmp/rcagent-autopsy-fixture
uv run --no-sync python -m evaluation.results.cognitive-autopsy-neurosymbolic-20261216.exercise --output /tmp/rcagent-autopsy-exercise
uv run --no-sync python -m tools.cognitive_autopsy_datasets --source /path/to/train.jsonl --output /path/to/new-slice --sha256 f3e8a72d321d9dff7b9d0fda5bf28bb5ecdf5705bfa0ba088acabb9ea1712de8 --families 32
```

The generator reproduces the active manifest fingerprint. `protocol.json`
records the predetermined scope. The source acquisition, adapter export and
comparison each have their own receipt; none substitutes for model execution,
the full repository gate or hosted receiving checks.

## Review and remaining empirical work

The initial independent Ponytail/Conductor review found two P2 defects, both repaired:
Unicode JSONL boundaries and finite-float failure accounting. The initial 110
focused tests passed; their receipt is retained in `focused-validation.json`.
GitHub review identified a third P2: shared visible clock-only or relation-only
sources could escape the family guard. That correction was independently
reproduced and reviewed. The receiving source passes 119 focused tests with
99.04% combined statement/branch coverage; see `review-followup.json` and
`receiving-focused-validation.json`. Whole-repository and hosted receiving
results remain separate gates.

The candidate register adds or refines MedEinst, BioScope, ProofWriter, FOLIO,
CLadder, hindsight-neglect, NLI4CT, MEDEC and controlled-source loaders without
promoting their access or rights states. Fresh neural execution needs the existing
pinned runtime/weights restored and a new D3 task prompt/parser frozen; the
historical clock worker answers a different task. The inspected runtime and
model cache are absent here, as recorded in `model-execution-feasibility.json`.
The exact HDC case-text and annotation snapshot, independent grouped evaluation,
semantic claim support and clinical qualification remain open under the existing
Track 12 work packages. Existing HDC ethics authorisation is unchanged.

The preliminary local full gate was intentionally interrupted after the initial
hosted Linux head passed 6,684 tests at 95.28% coverage. It had begun before the
final tests and repairs, so it is not receiving acceptance. Its blood-gas timing
failure was reproduced on both the working head and untouched base without a
semantic assertion failure or any change to deadlines. The exact logs and source
identity checks are retained in `local-preliminary/`. `hosted-initial-head.json`
records native checks before the family repair; subsequent heads require their
own native checks.
