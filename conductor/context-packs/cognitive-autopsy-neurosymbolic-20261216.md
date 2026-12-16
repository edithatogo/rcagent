# Cognitive autopsy: bounded inference and dataset increment

## Authority and ownership

The owner asked on 16 December 2026 to implement the recommendations from the
cognitive-autopsy, neuro-symbolic inference, Ponytail and Hugging Face review.
This increment belongs to Track 12, issue 116, coordinated with Track 13 D2/D3,
Track 17 decision gates and Track 20 comparisons. The HDC study remains open.

Starting commit: `ab23efb92ca988519341071470bd84dbf8fecaf0`.
Working branch: `codex/cognitive-autopsy-neurosymbolic-20261216`.

The integration lane owns plans, context, synthetic fixtures and receipts.
The inference lane owns `tools/cognitive_autopsy_comparison.py` and its tests.
The dataset lane owns `tools/cognitive_autopsy_datasets.py`, its tests and the
component dataset register. A separate agent reviews without editing. Only the
integration lane commits or publishes changes.

## Fit-gap and reuse

D2 already validates source-bound clocks and assertions, retains uncertainty and
conflicts, checks consistency, applies amendments and derives transitive order.
D3 filters by recipient and cutoff before rebuilding that partial order. Reuse
those implementations. The existing decision gate is a bounded policy gate,
not a general theorem prover or clinical entailment model.

The existing timeline comparison assumes its own source projection and known
clock targets. The new thin adapter compares D3-scoped pair queries, including
entirely unknown cases, without exposing filtered source text or scorer labels.
No new reasoning framework, graph database, runtime or dependency is justified.

Enrich the existing dataset register rather than duplicating candidates. A
local MedEinst training-pair adapter validates an immutable public source,
preserves complete case families and separates narrative inputs from scorer-only
condition and diagnosis labels. Acquisition is an explicit research exercise,
not a runtime download.

## Scope and evidence boundary

- Compare rules, supplied predictions and those same predictions checked against
  D3 temporal inference, using matched packets and complete attempt denominators.
- Preserve raw predictions, rejected claims, failures, abstention and useful
  coverage. Supplied predictions do not establish neural model execution.
- Freeze authored synthetic references before the exercise. Keep reference
  answers, condition names and family labels outside predictor inputs.
- Exercise late or unknown availability, different recipients, amendments,
  unknown order, contradictions and forged source bindings.
- Inspect a source-ordered slice of complete MedEinst training pairs. Do not
  inspect held-out test labels or redistribute raw source in this checkout.
- Preserve source-specific rights and access states. The exact HDC case-text and
  annotation bundle remains unresolved; existing ethics approval carries forward.

Committed new cases are authored synthetic material. Public dataset bytes and
producer/scorer files remain outside the checkout. Temporal consistency and exact
quotation do not establish clinical truth, actual awareness, causality or
culpability. Software, model and clinical qualification remain distinct.

## Validation and completion

Run focused adversarial and property tests, then the existing complete gate:

```sh
uv sync --locked --extra validate --extra test --extra lint --extra assurance
uv run --no-sync python -m tools.full_validation
```

Retain platform-specific failures and compare with the untouched base when
necessary; do not add skips or relax thresholds. Record changed-file hashes,
dataset revision and byte hash, exercise counts, independent review, local
results and hosted checks separately. Repair review defects before integration.
A synthetic pass does not complete CAW12, the HDC study or model qualification.

## Rollback

The adapters have no automatic runtime or clinical activation. Revert this
increment to remove them while retaining dated historical receipts. No frozen
source, result, dependency lock or security gate is changed to make it pass.
