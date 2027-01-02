# E5: frozen synthetic pedigree reading by three agent sessions

## Findings and scope

All 78 original submitted choices matched the prospectively frozen reference: **26/26 in each representation**, with **zero critical misreads among 17 prespecified critical questions per representation**. All eight families received all-correct scores in each representation. The observed paired family-score differences were zero. This small ceiling-limited instrument does not establish equivalence or general superiority. These are correlated machine-session observations, not human observations or clinical validation. The original [primary analysis](primary/analysis.json) is unchanged by this report or the separate adjudication.

| Assigned representation | Exact choices matching the key | Critical misreads | Abstained / missing / invalid | All-correct families |
| --- | ---: | ---: | ---: | ---: |
| Annotated PNG only | 26/26 | 0/17 | 0 / 0 / 0 | 8/8 |
| Same PNG plus actual production reading text | 26/26 | 0/17 | 0 / 0 / 0 | 8/8 |
| Canonical JSON text | 26/26 | 0/17 | 0 / 0 / 0 | 8/8 |

The scorer also recorded zero unsupported-image-input slots because every assigned image was reported as viewed. **Image use is supported by reader and session-final attestations with matching filenames; an independently exportable raw tool-call trace was unavailable.** The retained [coordinator freeze](original/submissions-freeze.json), [input-compliance report](derived/input-compliance.json) and independent review explicitly preserve this distinction. Zero unsupported slots must not be described as independently verified image-tool execution.

The [family matrix](derived/family-score-matrix.pdf) shows each score and assigned session; the [CSV tables](derived/modality-summary.csv) and [78-row question table](derived/question-records.csv) retain the exact denominators and individual responses. [Machine-readable summary](derived/summary.json) and [figure caption](derived/figure-caption.md) are supplied for the single consolidated programme manuscript.

## Frozen inputs and execution chronology

The rendered implementation was exactly `5b1849dd56059c9b2ac2d155174824d413445c43`, package 0.4.0 with canonical schema 0.3.0. Results are bound to that source. They are not automatically evidence for the historical 0.3.2 package or a later changed implementation.

Eight original synthetic connected families contained eight or nine represented people. There were 26 fixed multiple-choice questions, including 17 prespecified critical items. Case sources, literal reference meanings, choices, assignments, prompts and analysis were fixed before reader execution. The previously exposed eight-case development pack and simple-trio topology variants remained excluded. Familiar pedigree constructs are not claimed to be absent from model training. The [frozen protocol](../../e5/protocol-v2.md) and [asset freeze](../../freeze-e5-assets-v2.json) retain these boundaries.

The final asset freeze was committed at `37b6eb8e480ed489e6a65e0ee0a48db604e86001` and bound 111 prepared files. Independent preparation review checked all eight native-to-graphical transforms, metadata removal, hashes and reader inventories. It also inspected representative final PNGs. It was an unblinded engineering review and contributed no reader outcome.

| Event | Retained timestamp, UTC on 2 January 2027 |
| --- | --- |
| Coordinator admitted the frozen pack | 07:43:52.947536 |
| All three original submissions frozen | 07:47:37.732877 |
| Unchanged scorer execution | 07:48:47.034661–07:48:47.162677 |
| Primary output freeze | 07:49:08.164945 |

The primary output was committed separately at `2a28bb91794793f5cc0214f08f0e924023047d7a` before adjudication. Its SHA-256 is `2db178c1285f4c6c8693498f85dca91c9eecbb8a7511d79f765d49d689bdb490`. The executed scorer's SHA-256, `798f014cf47c1f69399acddd1c366d1ec832f14d7508318ab7296f07cfdcb457`, matches the prospective freeze. [Execution receipt](execution/receipt.json), [primary freeze](primary-freeze.json), stdout and stderr are retained. Original response and dispatch hashes were checked before execution and remained unchanged afterward. These timestamps establish sequencing; they are not per-reader response-time measurements.

## Sessions, assignments and exact configuration disclosure

The coordinator dispatched three fresh sessions with `fork_turns=none`, no model or reasoning override, no provider switch and no paid external call. Each session received only its designated directory in the instructions. Repository access, peer-response access, reference access, browsing and delegation were forbidden. The assigned-file boundary was checked; a complete activity trace or enforced filesystem isolation is not established by these records.

Every family appeared once for each reader and once in each representation across readers. No reader received the same family in a second representation. Choice and case ordering used the frozen deterministic seed 20270102; this was not random sampling from a clinical population. Returned answer order matched the assigned order in all three submissions.

| Session | Reported model | Annotated-image questions | Image-plus-reading questions | Canonical questions | Exact matches |
| --- | --- | ---: | ---: | ---: | ---: |
| R01 | GPT-6 Astra Pro | 10 | 10 | 6 | 26/26 |
| R02 | GPT-6 Astra Pro | 6 | 10 | 10 | 26/26 |
| R03 | GPT-6 Astra Pro | 10 | 6 | 10 | 26/26 |

All three raw model records identify the provider as `unavailable`, and revision, temperature and reasoning configuration as `null`. Admission records likewise describe backend revision and sampling parameters as not exposed. These fields were preserved rather than inferred. All 78 optional confidence values are null; no calibration analysis was performed. Exact [configuration records](derived/reader-configurations.json), the three dispatch prompts and original responses remain available under `original/`.

The 16 assigned image-case exposures have matching successful-viewing attestations. This is evidence about what the readers and their final reports declared; it does not replace independent raw image-tool call records. Input-use and blinding adherence beyond these records remain incompletely auditable.

## Representations and scoring

The PNG condition used the actual native Mermaid rendering path and default theme. Preparation retained the production graph, ordinary node annotations and legend, removed the designated visible reading-alternative group and nonvisual source metadata, and rasterised at 1800 pixels wide. Cropping used the actual rendered reading-heading coordinate and retained the native width. The same PNG bytes were supplied in both image conditions. The reading condition additionally received the actual production reading text; canonical mode received the validated parsed record. These are complete information conditions, not an isolated comparison of visual reasoning with text reasoning.

The primary endpoint was exact agreement with a fixed choice identifier. Incorrect, abstained, missing, invalid and unsupported-image-input classifications were separate. A critical misread was an incorrect, non-abstaining submitted choice on a flagged question. The 17 critical items are repeated across three representations, yielding 51 dependent critical exposures; they are not 51 independent clinical cases.

The frozen scorer processed all three original submissions once. No reference answer, input, choice or denominator was changed. All 26 question-level triples were unanimous across their assigned conditions. This is descriptive cross-condition concordance, not an inter-rater reliability statistic under identical inputs. No population test, confidence interval, equivalence or noninferiority test was performed. Short observation phrases are retained but were not added as a new scored endpoint.

## Separate adjudication and independent review

The [independent results review](independent-review/E5-independent-results-review.md) independently recounted the 78 question slots and 51 critical exposures, checked all original inputs and assignments, and reconciled every primary row. It reread all 26 reference meanings against the eight sources and performed additional unblinded image spot checks. It found no material discrepancy, source/key mismatch or question requiring exclusion. The executed reconciliation script and exact machine-readable review are retained alongside it.

There were no choice disagreements to resolve. The separate [adjudication record](adjudication.json) recommends no answer replacement, key amendment, question exclusion or denominator adjustment. No alternative scoring or sensitivity reclassification was performed. The primary result remains an immutable original result; the engineering reviews do not add participant observations or owner clinical assessment.

## Negative findings and interpretation limits

The study reached a ceiling in every condition. Observed paired differences were zero; the small, deliberately constructed instrument does not establish equivalence or general superiority. It did not discriminate the conditions on its chosen endpoint. Further interpretation must retain that negative methodological finding.

The images contain substantial readable annotations, and several responses explicitly cite those labels. Perfect closed-choice performance therefore does not establish bare-symbol recognition, unassisted edge tracing, free-text reconstruction or diagnostic reasoning. The alternatives themselves constrain the task. The study did not measure the additional value of the reading alternative for a human or screen-reader user.

The three sessions share the exposed model family, the questions within each family are dependent, and case selection was purposive. Reference creation and peer review were agent-based engineering activities. No independent human ground-truth assessment is claimed. Unknown backend and sampling details limit exact regeneration of model responses even though the frozen inputs and deterministic scoring can be reproduced.

Only the specified default-theme images, their exact resolution and this source revision were tested. The result does not establish performance on real pedigrees, other themes or export conditions, accessibility certification, clinical validity, cultural acceptability or owner approval. No human participants were recruited, and no owner clinical-assessment receipt is created by this study.

The [failure and limitation log](failure-log.json) preserves the pre-execution crop-method finding, the actual malformed-input scorer regression, the first preparation's raster-stderr retention gap, the resolved preparation rerun, and the unresolved activity-trace and ceiling limitations. There were no failed primary scorer executions or failed reader submissions in this admitted run. Earlier failures are not relabelled as successful first attempts.

## Reproducibility and manuscript integration

`analysis/derive.py` reads immutable primary outputs and frozen inputs, checks their identities, and emits five CSV tables, four JSON summaries, a caption, and the same figure in PNG/PDF/SVG. It does not rescore or change the reference. `analysis/reproduction-receipt.json` records an actual repeat derivation and byte comparisons of the deterministic outputs; that check is not a new reader attempt. All 13 deterministic exported tables, summaries, caption and figure files reproduced byte-for-byte. The derivation recorded Python 3.12.16 and Matplotlib 3.10.8; its timestamped execution receipt is intentionally not expected to reproduce byte-for-byte.

From the repository root, the derivation can be repeated with a new output directory:

```sh
python conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/experiments/evidence/e5-reading-v2/analysis/derive.py \
  --study-root conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/experiments/evidence/e5-reading-v2 \
  --programme-experiments conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/experiments \
  --output /path/to/new-e5-derived-output
```

Use this result as one bounded representation study within the consolidated standards, implementation, interoperability and qualification manuscript. It supports exact-choice reading of the admitted synthetic representations under the recorded conditions. It does not independently support a clinical-release or 1.0-readiness conclusion.
