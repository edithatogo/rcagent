# Learned clock-role development pilot

This bundle records actual train-only classical fitting and local GLiNER2.5
inference through the existing source-bound timeline comparison. It preserves
all 48 case/arm attempts: 12 cases for each of four methods. The references are
visible invented development material, with 29 known and seven unknown slots.

## Observed comparison

| Method | Correct known slots | Known slots unanswered | Unknown slots answered | Cases |
|---|---:|---:|---:|---:|
| Explicit abstention control | 0/29 | 29 | 0/7 | 12 |
| Existing linkage rules | 9/29 | 20 | 0/7 | 12 |
| Train-only TF-IDF and logistic regression | 22/29 | 7 | 1/7 | 12 |
| Untuned GLiNER2.5 small | 27/29 | 2 | 3/7 | 12 |

All answered known slots matched both their literal value and supporting
evidence. That conditional accuracy does not include the unknown-slot errors:
GLiNER supplied three answers where the reference required uncertainty, and the
classical arm supplied one. Greater coverage therefore does not establish that
either model is safe to promote. The [complete comparison](./observed/evaluation.json)
retains per-case results, unknown overclaims, abstentions and paired differences.

The rules recognised three cases and abstained on nine. The classical arm
answered at least one slot on nine cases and abstained on three; GLiNER returned
eligible answers on all 12. Both optional worker processes and all 24 worker
case computations completed. No model was retried or tuned after these scores.

## Inputs and task boundaries

The [literal design](../../../tests/fixtures/timeline-learning/design.json) and
[manifest](../../../tests/fixtures/timeline-learning/manifest.json) were frozen
before the new producer in local commit `894d074`. Twelve training cases contain
48 candidate clock witnesses: one known event, recording and availability clock
plus one explicitly unrelated clock per case. Twelve scoring cases contain 39
candidates and include negation, planned assertions, Unicode, missing clocks,
conflicting accounts and unspecified recipients.

This is candidate-conditioned clock-role selection. It does not discover events
or establish that a described event occurred. The `test` partition is the
software scoring partition of visible development material. The authored
training and scoring groups share wording patterns; they are not independently
sampled clinical families. Clock roles also use fixed hour values that can
confound the pretrained extractor. Classical features mask those literals.

`tools.timeline_learning` validates the whole existing manifest before exposing
training labels. It emits source context of 80 characters before and 40 after
each supplied clock witness, masks clock values, and excludes development/test
labels from training records. IDs never enter the classifier features. Exact
duplicate witnesses, score ties and multiple candidate winners for one role
abstain. Declared failed/timeout/invalid cases contain no invented scores;
successful cases require complete candidate ledgers.

## Methods and pinned execution

The classical arm uses scikit-learn 1.8.0, train-fitted word unigram/bigram TF-IDF
and logistic regression with C=1, balanced class weights, maximum 1,000 iterations
and random seed zero. Its exported vocabulary, IDF, coefficients, intercepts,
classes and runtime identity are in [the fitted model receipt](./observed/outputs/classical/model.json).
Sorting feature/label pairs before fitting prevents opaque IDs changing training
row order. No development or test examples fit the vectoriser or estimator.

The pretrained arm uses [Fastino GLiNER2.5 small](https://huggingface.co/fastino/gliner2.5-small-v1/blob/b5d42bf7dc7d01c40304ae4ed43c2f13c325a75b/README.md),
revision `b5d42bf7dc7d01c40304ae4ed43c2f13c325a75b`, with the supported
`AutoExtractor` boundary loader in gliner2 2.2.0. The 295,567,700-byte safetensors
payload was verified against publisher SHA256
`4ee982787ace270d4bf15dbcb28ced38e0aa201372347114ceedd6336055de2b`.
All six selected model/tokenizer/config/card files total 303,936,901 bytes.

The actual runtime is Python 3.12.16, Transformers 5.23.0 and torch 2.14.1+cpu,
CPU FP32, four intra-op threads, one inter-op thread, no quantisation or compile.
The fixed schema explicitly includes affirmed, negated and planned event
assertions. Extraction uses threshold 0.5, flat overlap handling and `max_len=4096`;
these short inputs also have a fixed 2,048-byte source bound. Scores remain
uncalibrated. Original half-open character offsets are converted to exact UTF-8
byte witnesses; unmatched entities are retained and never repaired into gold.

The [hashed optional dependency lock](./requirements.lock) remains separate from
core dependencies. Installed wheel RECORD payloads were checked before execution.
The [loader review](./setup/loader-review.json), [model acquisition](./setup/model-acquisition.json)
and [installed runtime inventory](./setup/runtime-inventory.json) retain their
different provenance. Model weights stay outside the repository.

Each worker uses the existing `document_run` exclusive run ledger, with a
120-second direct-child budget and bounded captured streams. The worker also
installs the previously reviewed kernel seccomp rule denying new socket,
socketpair and connect calls; the actual IPv4/IPv6 probes returned EPERM.
This does not establish general filesystem isolation, descendant containment,
hard memory limits or tamper-resistant execution.

## Actual resources

The classical process completed in **1.081 seconds**, with **149,741,568 bytes**
peak RSS (about 143 MiB). Its load/import/vectorisation/fit stage took 1.074 seconds.
The GLiNER process completed in **10.891 seconds**, with **1,152,204,800 bytes**
peak RSS (about 1.07 GiB). Its verification/import/load stage took 9.968 seconds.
Each case retains its own prediction duration and process peak observation.

These are single observations in the current x86_64 Linux container. Integrity
hashing warms file caches; stage timings include the operations named above.
There is no laptop, battery, cold-cache, dedicated-resource or hosted Actions
performance qualification. The larger public-data classical experiment has
its own [separate denominator and results](../temporal-data-review-20261213/README.md).

## Review, failures and reproduction

Independent review fixed a prompt/negated-label mismatch before inference.
A second review reproduced a missing-worker failure: `capture:null` caused the
initial evaluator to abort. The corrected evaluator retains all 48 attempts and
24 model failures in the same counterfactual probe. Per-case candidate validation
also prevents one malformed score ledger erasing other cases. These were
engineering probes, not observed model failures.

The final [review](./review.json) binds the 77-test core and corrected evaluator.
The [protocol](./protocol.json) preserves both unexecuted plan revisions and
their pre-execution corrections. Final run fingerprint:
`sha256:7d4a73f614fb7d4f5eaab8f78f1333479c5af60b94186a340ec82cb2f769e534`,
frozen at local commit `e62e541` before the two workers ran. Remote publication
and receiving validation are recorded by the integration PR.

The worker reads only the [training input](./inputs/training.json) when fitting
and the [reference-free scoring views](./inputs/test-views.json) when predicting.
The evaluator subsequently reads the separately frozen references. It records
the actual worker and pure scoring receipts separately: the latter's
`model_executed:false` describes the scorer's own role, not a denial of the
retained worker execution.

For reproduction, recreate the pinned optional environment and verified public
artifacts in a new directory. The preparation and execution scripts require new
output paths and refuse existing run identities. The archived plan contains the
exact paths of this execution; a new host needs its own reviewed path-bound plan.
Re-evaluate the retained receipts with `evaluate.py --work <archived-observed>
--output <new-result.json>`. Do not overwrite earlier outputs or reuse this
development score as a sealed test result.
