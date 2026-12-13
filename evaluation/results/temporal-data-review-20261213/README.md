# Public temporal data development experiment

This bundle records an actual inspection and a fixed classical comparison on
MAVEN-ERE 1.0. It supplies labelled, general-domain temporal relation evidence.
It does not supply clinical incident timelines, recipient-availability labels
or an independent test of a frontier model.

The learned lexical baseline improved macro F1 while losing accuracy,
multiclass Brier score and log loss to the training-majority control. This
negative comparison remains part of the result; no settings were tuned after
the validation scores were observed.

## Source, rights and selected data

The primary source is [THU-KEG/MAVEN-ERE at the inspected revision](https://github.com/THU-KEG/MAVEN-ERE/tree/ac81a9711a69f43f55bfbc50b3bb573fd11c64b0).
The [original paper](https://aclanthology.org/2022.emnlp-main.60/) describes
human event/coreference, temporal, causal and subevent annotations over English
Wikipedia documents. Its ethics section identifies the underlying MAVEN and
Wikipedia terms as CC BY-SA 4.0 and CC BY-SA 3.0. The repository carries GPL-3.0;
the authors' [MAVEN-FACT follow-up](https://aclanthology.org/2024.findings-emnlp.651/)
also identifies MAVEN-ERE as GPLv3. These layers remain distinct.

The source review authorised local research inspection with original attribution
and licence references retained. Raw text, tokens, titles, annotation pairs and
model feature/reference arrays remain outside the repository. This bundle
publishes aggregate counts, opaque hashes and independently authored experiment
code. It makes no blanket relicensing or distribution-compatibility claim.
See [the exact source observations](./sources.json).

The first publisher download returned a forbidden HEAD response and then an
HTML page. The alternative Google Drive download linked by the pinned README
provided a ZIP of **19,635,238 bytes**, SHA-256
`e7053ef322bcfcc7b89c02d86677a0e182bca472b881b91741d9db1cd13792b9`.
The archive URL is not version-addressed; this locally verified digest binds the
observed bytes. Both unsuccessful preflights and the successful alternative are
retained. Acquisition took 8.067 seconds on this container.

All 4,480 original rows were parsed for ID, exact-title, source-sentence and
raw-row hashes. Original partitions contain **2,913 training**, **710 validation**
and **857 test** documents. There were no repeated identities within partitions
or exact ID/title/source/raw-row overlaps across partitions. These are
conservative grouping checks: related topics, near duplicates and pretrained
model contamination have not been excluded. Test rows have event-mention
candidates and TIMEX fields, but no published temporal, causal, subevent or
event-coreference ground truth.

The annotation inspection selected the first **128 training documents** in
original file order before any model fitting. All passed the declared
structural checks: 4,210 event/coreference chains, 4,516 event mentions, 835
TIMEX annotations, **66,297 temporal relations**, 2,036 causal relations and
439 subevent relations. No invalid IDs, token offsets, relation endpoints or
duplicate edges were observed. Whitespace-joined token spans matched the
supplied mention strings, but this is not a UTF-8 source mapping or independent
semantic annotation audit. The inspection took 1.210 seconds.

## Fixed classical experiment

The [classical plan](./classical-plan.json), [script](./classical.py) and
inspection dependency were committed before fitting in local freeze
`ec439c5`. The actual start receipt binds the exact plan and script digests;
remote publication of an equivalent tree is recorded by the integration PR.

Training uses the same first 128 documents; evaluation uses the first **32
validation documents**. The task is conditioned on the publisher supplying
the positive relation candidates, their direction, event/coreference/TIMEX
identities and spans. It asks which of six relation types labels each supplied
pair. It does not discover events, propose open-world pairs or measure recall
against absent/unlabelled relations. Unlabelled pairs are never invented as
negative examples.

For each endpoint, select the earliest source mention and use its kind, literal
trigger and source sentence. Fit word unigram/bigram TF-IDF on training examples
only, followed by scikit-learn 1.8.0 logistic regression with balanced class
weights, C=1, LBFGS, maximum 1,000 iterations and random seed 0. Neither relation
labels, split labels nor opaque endpoint IDs enter the feature text.

Two controls use the same candidate denominator: the training-majority label
with training empirical class probabilities, and source order predicting
BEFORE when the left endpoint occurs first in the text and otherwise abstaining.
The latter abstains because reversing source order does not justify inventing
an AFTER label or another relation.

No selected documents were rejected. The 32 validation documents supplied
**12,571 positive candidates**. All six classes remain in the macro F1 and
confusion denominator even though this validation slice contains no BEGINS-ON
examples. The zero is preserved below rather than silently dropping the class.

| Published relation | Training candidates | Validation candidates |
|---|---:|---:|
| BEFORE | 58,652 | 11,369 |
| BEGINS-ON | 52 | 0 |
| CONTAINS | 6,743 | 1,092 |
| ENDS-ON | 24 | 3 |
| OVERLAP | 405 | 64 |
| SIMULTANEOUS | 421 | 43 |
| Total | 66,297 | 12,571 |

| Arm | Accuracy, all candidates | Macro F1, six classes | Coverage | Brier score | Log loss |
|---|---:|---:|---:|---:|---:|
| TF-IDF + balanced logistic | 83.81% | 0.2245 | 100% | 0.2320 | 0.4253 |
| Training majority/prior | 90.44% | 0.1583 | 100% | 0.1751 | 0.3545 |
| Source order, otherwise abstain | 77.09% | 0.1470 | 84.32% | Not defined | Not defined |

The learned arm correctly classified 579 of 1,092 CONTAINS pairs, but only one
of 64 OVERLAP and two of 43 SIMULTANEOUS pairs; it missed all three ENDS-ON
pairs. The BEFORE majority explains why accuracy alone overstates useful
temporal coverage. Conversely, a macro F1 improvement does not make this model
an accepted timeline component.

Equal-document accuracy differences were paired over the 32 validation
documents. The learned arm minus majority control was **-5.97 percentage
points**, with a 1,000-resample document-bootstrap percentile interval of
**-11.67 to -0.79 points**. The comparison against source order was **+14.81
points**, interval **+6.97 to +22.86 points**. These development intervals assume
document sampling units and do not establish independence of underlying topics.
They use equal document weights, whereas the main accuracy table pools pairs.

The result includes complete confusion matrices and 10 equal-width confidence
bins. ECE was 0.0268 for logistic and 0.0197 for the training-prior control;
these small development-slice figures do not establish calibrated reliability
or a clinically acceptable risk threshold. Brier score is the mean sum of the
six squared probability errors; lower is better.

## Actual execution and resources

One fit completed in 122 iterations with no captured warnings. Training
vectorisation plus fitting took **9.471 seconds**; validation vectorisation,
prediction and probabilities took **0.339 seconds**. The vocabulary contained
40,720 features. Two numerical threads were declared. Whole-process peak RSS
was **413,672 KiB**, about **404 MiB**, including imports, preparation and fitting.
These are Linux container observations with no cold-cache, laptop or hosted
Actions performance claim. The archive hash was unchanged after execution.

The runtime used scikit-learn 1.8.0, NumPy 2.4.6, SciPy 1.17.0, joblib 1.6.0 and
threadpoolctl 3.8.0 from the shared optional
[pinned learning environment](../timeline-learning-20261213/requirements.lock).
No model weights or external inference service were used by this classical
experiment. The script makes no network calls, but no network sandbox is
claimed for this process.

## Evidence and reproduction

- [Acquisition receipt](./acquisition.json) and [initial start record](./acquisition-start.json).
- [Inspection plan](./inspection-plan.json), [executed reader](./inspect_archive.py),
  [aggregate inventory](./observed/summary.json),
  [128-document annotation inventory](./observed/training-inventory.json) and
  [all-partition hash inventory](./observed/metadata-inventory.jsonl.gz).
- [Classical start record](./classical-observed/start.json),
  [full results](./classical-observed/summary.json),
  [all selected document dispositions](./classical-observed/document-ledger.json)
  and [paired document scores](./classical-observed/per-document-scores.json).
- [Independent review of the separate synthetic clock worker](./timeline-worker-review.json).
- [Checksums](./SHA256SUMS).

For reproduction, obtain the author-linked archive outside the repository and
verify the archive digest above. The current `acquire.py` keeps an exclusive
output directory and a 300 MiB budget. The observed acquisition used the
byte-identical archived `acquire-executed.py.txt`; its current Python version
differs only in the spelling/import of `datetime.UTC`. The initial reader was
executed as `inspect.py` and renamed to `inspect_archive.py` with unchanged
bytes to avoid shadowing Python's standard library.

Run the reader with the plan digest
`6ed728214c9d2a80dce867ed684f1138dbc3e9fb09a7ec006486233af9746876`
and the verified archive digest. Run `classical.py` in the pinned optional
environment with plan digest
`6ee48a5891935c34e89a8813280f1a5ca3bb4c1996efb757b4b85965fbe912f0`
and script digest
`1a9a0fffda6be2585b38315326dcb972f9c419bab8ef71b0e8eb942cc052a74a`.
Both require new output directories; use `--help` for the exact arguments.

The empirical scope remains public general-domain development. HDC and clinical
temporal bundle admission, strong encoder or generative temporal arms, matched
frontier comparisons and reviewer correction-time studies remain separate work.
