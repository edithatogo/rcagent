# Document and timeline empirical pilot — 13 December 2026

This increment extends Tracks 19 and 20 from the received engineering work in
PR #265 at `5759167dfb2c7c2e01ffce479dd17872debe2965`.
Its associated receiving PR is [#266](https://github.com/edithatogo/rcagent/pull/266);
that live PR records final source checks and normal merge separately. It executes bounded
public/synthetic development experiments, records negative findings and preserves
every earlier protocol and result. Track 12 retains scientific ownership and
Track 13 retains assurance; no parallel study platform or clinical acceptance
is introduced. The [context pack](../context-packs/timeline-empirical-pilot_20261213.md)
records the authorised scope. Dates use Australia/Brisbane.

## Delivered implementation

`tools.timeline_learning` composes the existing manifest validation, D0 witnesses,
clock interpretation and timeline scorer. Only training cases expose labels.
The train-only feature bridge masks clock values and excludes opaque identifiers;
strict source, candidate and score validation rejects missing, duplicate,
nonfinite and mismatched records. Ties, duplicate witnesses and competing role
winners abstain. Explicit failed/timeout/invalid cases retain their denominators
without invented scores. This is a candidate-conditioned role selector, not an
event-discovery system or a clinical inference authority.

Seventy-seven discriminating tests cover partition leakage, changed test labels,
renamed IDs, Unicode byte boundaries, role ambiguity and failed-case accounting.
The focused core achieved 98.52% coverage with branches enabled and zero strict
typing diagnostics. Actual optional fitting/inference is recorded independently
from the pure core's input/output validation. Model packages remain outside the
core dependency lock and normal CI downloads no weights.

## Actual clock-role experiment

The [learning bundle](../../evaluation/results/timeline-learning-20261213/README.md)
contains twelve training and twelve scoring cases, with four methods and all
48 case/arm attempts. Literal references were frozen at local `894d074` before
the new producer. The final reviewed 35-artifact execution plan was frozen at
`e62e541` before the two worker processes. No fit or inference was retried after
the scores were observed.

| Method | Known clocks correct | Known clocks unanswered | Unknown clocks answered |
|---|---:|---:|---:|
| Explicit abstention | 0/29 | 29 | 0/7 |
| Existing linkage rules | 9/29 | 20 | 0/7 |
| Train-only TF-IDF + logistic | 22/29 | 7 | 1/7 |
| Untuned GLiNER2.5 small | 27/29 | 2 | 3/7 |

Higher recovery includes unsupported answers on unknown cases. Both learned
methods incorrectly use an unrelated quoted clock as event time; GLiNER also
uses unrelated backup/build clocks as recipient availability. The visible
training/scoring material shares wording and fixed role/hour values; the
classical features mask hours, while the pretrained model sees original text.
This prevents a generalisation or model-ranking claim. All conditional known-slot
answers had matching source support, but that does not remove the unknown errors.

The classical process took 1.081 seconds and peaked at 149,741,568 bytes RSS.
GLiNER took 10.891 seconds including integrity/import/load work, peaking at
1,152,204,800 bytes RSS. Its pinned 74M-class checkpoint contains 73,881,879
parameters; the payload hash, gliner2 2.2.0 boundary loader, Transformers 5.23.0,
CPU torch 2.14.1+cpu, FP32, schema and threshold are retained. These are one-process
container observations, with no laptop or Actions resource qualification.

Independent review corrected an initial assertion-time prompt mismatch and
reproduced a missing-worker `capture:null` evaluator failure before inference.
The final evaluator retains all failed cases and validates each completed case
before aggregate scoring. The negative probe is an engineering check and is not
counted as a model attempt.

## Compact local generator and retained runtime repair

The [generator bundle](../../evaluation/results/timeline-generator-20261213/README.md)
adds Qwen3.5-0.8B at exact revision `2fc06364715b967f1860aea9cf38778875588b17`
to the unchanged twelve source/query views. This extension was designed after
the earlier four-arm result and is explicitly exploratory. Both the first
execution and its runtime repair were frozen locally and published as identical
Git trees before their respective attempts.

All four original processes failed after native loading and before case
generation. The checkpoint's 873,438,784 elements include 15 auxiliary MTP tensors
with 20,452,864 elements that the pinned native loader intentionally excludes.
Independent meta-only construction verified the remaining 473 named tensors,
shapes and tied head. The versioned repair checks this exact 852,985,920-parameter
native profile while retaining CPU/dtype constraints; it does not simply remove
the original guard. Prompt, weights, token IDs, decoding and budgets are unchanged.
The initial controller-directory setup error is also retained separately.

The four repaired processes produced **12 observed generation starts and 12
returned token sequences**, totalling 1,426 output tokens. Four responses passed
the frozen admission, recovering **12 of 29 known slots**. Seventeen known slots
remain unanswered. Eight responses were invalid: one exhausted the 192-token
budget without EOS, three had malformed role payloads, and four supplied invalid
or unsupported evidence. All seven unknown targets occur in those invalid cases;
**zero admitted overclaims is not safe-abstention evidence**. No generated output
was repaired, and no prompt/model/decoding setting was tuned after scores.

The combined ledger contains **72 rows**: the original 48 four-arm rows, twelve
initial generator failures and twelve repaired generator attempts. There are
eight observed generator processes and 24 generator case slots across the two
plans. Reusing earlier rows does not count as rerunning their fit or inference.
The original five-arm failure evaluation remains unchanged.

CPU BF16/eager generation took 5.340–16.324 seconds per case, median 9.355 seconds,
and maximum observed process RSS was 2,658,029,568 bytes (about 2.48 GiB). These are
container observations, not laptop or Actions qualification. The generated
responses demonstrate executable local inference, while the invalid outputs and
visible/fixed-hour fixture prevent qualification or a general model ranking.
The [frontier handoff](../../evaluation/results/timeline-empirical-pilot-20261213/frontier-handoff.md)
provides exact same-evidence messages and bounded execution requirements once an
approved provider and pinned model are available; no frontier call is claimed.

## Labelled public temporal data

The [MAVEN-ERE bundle](../../evaluation/results/temporal-data-review-20261213/README.md)
records primary-source rights review, acquisition, exact archive/member hashes,
all 4,480 original document identities and a scoped development admission.
The selected 128 training and 32 validation documents contain 66,297 and 12,571
positive temporal pairs respectively. Gold endpoints, direction, coreference
and TIMEX spans are supplied; absent pairs are not labelled negative. The
six-class classifier therefore measures relation typing conditional on gold
candidates. Test annotations are unavailable and no test score is claimed.

| Method | Accuracy across pairs | Macro F1, six classes | Coverage |
|---|---:|---:|---:|
| TF-IDF + balanced logistic | 83.81% | 0.2245 | 100% |
| Training majority | 90.44% | 0.1583 | 100% |
| Source order / abstain | 77.09% | 0.1470 | 84.32% |

The learned arm improves macro F1 but loses accuracy, Brier score and log loss
to the training-prior control. It misses all three ENDS-ON relations and identifies
only one of 64 OVERLAP cases. Validation contains no BEGINS-ON examples; that
class remains in the six-class macro denominator. Equal-document paired
accuracy difference against majority is -5.97 percentage points, with the frozen
1,000-resample bootstrap interval -11.67 to -0.79. Development ECE and confidence
bins are descriptive, not acceptable-risk calibration. The actual fit took
9.471 seconds, prediction 0.339 seconds, and process RSS peaked near 404 MiB.

Exact ID/title/source/raw-row duplicates were absent across partitions. Related
topics, near duplicates and pretrained contamination remain unexcluded. The
[component register](../research/cognitive-autopsy/component-datasets.json)
adds only this selected general-domain development slice. Collection-level and
clinical admission flags remain false. Layered GPL/CC-BY-SA source terms and
attribution are retained; raw narratives and annotation pairs are not published
in this repository. Primary sources are linked in the bundle and citation register.

## Paired document ingestion and Granite candidates

The [document bundle](../../evaluation/results/document-timeline-pilot-20261213/README.md)
freezes six invented one-page PDF/image pairs, one style family and 30 literal
slots before execution. All six native, six Docling 500M and six strict
postprocessing attempts completed. Original, native-derived and model-derived
source identities remain distinct. The evaluator binds original page inputs,
raw generations, EOS/token records, exports, declared transforms and fresh UTF-8
witnesses. Independent replay reproduces the archived result without new inference.

All three text conditions recover 23 of 23 known slots and abstain on all seven
unknown slots. After the declared whitespace-only paragraph reconstruction,
both extracted conditions match all six reference paragraphs: zero character
edits across 621 reference characters and zero known-slot loss from original.

The pinned 500M model used CPU FP32 and a single coarse 512-square tile from each
full 1024-square page. Generation took 4.147–10.441 seconds; maximum process RSS
was 3,851,603,968 bytes, about 3.59 GiB. Native extraction took 0.021–0.035 seconds
inside the producer with maximum RSS 35,889,152 bytes. This easy, visible
one-family result does not qualify scans, tables, handwriting, complex geometry
or clinical documents. Single container trials with warm caches are not target
laptop or hosted Actions measurements.

The exact registered Granite Docling v2 2B, Granite Vision 5.0 4B and Granite
Embedding 748M Vision R2 remain conditional challengers. This fixture has no
residual error to justify the larger conversion, regional visual extraction or
visual retrieval run. A separately frozen challenging document set is the next
meaningful step. Their source/version/runtime requirements remain in
[document models](../research/cognitive-autopsy/document-models.md), without
substituting publisher benchmark claims for measured incident performance.

## Reconciled track state and remaining inputs

| Package | State supported by this increment | Next required evidence |
|---|---|---|
| DE03 | Partial: six actual pinned 500M runs and reviewed derivatives | Broader documents/transforms and repeated device measurements |
| DE04 | Partial: earlier DocLayNet development slice retained | Wider layout/table/retrieval admission and overlap audit |
| DE05 | Conditional, no challenger run | A demonstrated residual on a separately frozen challenge set |
| DE06 | Partial: actual paired ingestion-loss/resource analysis | Representative inputs and laptop/Actions measurements |
| TC03 | Clinical source input still missing | Exact intended HDC case-text/annotation bundle; existing ethics is not requested again |
| TC04 | Partial: real classical/GLiNER/compact-generator development plus public temporal labels | Counterbalanced source families, broader roles and qualified local components |
| TC05 | Unexecuted frontier comparison | Available approved provider, pinned model/configuration and bounded resource terms |
| TC06 | Partial: complete errors, descriptive calibration and resources | Held-out risk thresholds, reviewer correction time and prospective adaptation decision |

MIMIC code remains a source of definitions and processing logic, not clinical
records or temporal gold. THYME/i2b2 underlying clinical inputs still require
available appropriately accessed bundles. No clinical cases, paid compute,
frontier calls, fine-tuning or supported-runtime promotion is claimed.

The SearchRight source revision remains `444c5199c0887c0259fe47c3d2545b5c6b877d6d`;
its observed facade rejects live/network execution and no callable service is
available. The existing weekly official-source watch and explicit web/fetch
fallback remain the route for policy updates. A stored SearchRight plan is not
an executed search. A [read-only operational recheck](../../evaluation/results/timeline-empirical-pilot-20261213/policy-watch-recheck.json)
confirms that the existing watch is enabled for Mondays at 08:00 Australia/Brisbane,
with the next scheduled run on 14 December 2026. Its 7 December run completed
and retained source-verification discrepancies; this metadata check does not
resolve those policy questions. Track 14 and the active policy work retain source-edition
and applicability ownership; this increment does not merge their separate drafts.

## Validation, review and receiving

The [integrated validation receipt](../../evaluation/results/timeline-empirical-pilot-20261213/integrated-validation.json)
retains the complete compressed local log after merging the separately received
blood-gas PR #233 at `c389877e5d8143525df92b2c93f3aa9cab284dc0`.
The earlier 5,549-pass validation and its original log remain separate artifacts. Ruff, formatting, ty, strict
basedpyright with zero allowances, Bandit, Vulture, governance and seven regression
cases passed. The full suite ended with **5,710 passed, 52 failed, 11 skipped**
and **94.52% combined coverage with branches enabled**. Independent comparison confirms
the same 52 failing test IDs as the previous increment; a standalone AF_UNIX
creation again fails with EPERM on this host. No test, baseline, gate or coverage
threshold was weakened. Hosted source checks must pass before merge.

Independent agents reviewed the core, loader, evaluator failure boundaries,
source rights, full denominators, retained hashes and both empirical replays.
The result directories retain separate review receipts and checksums. The
[JSON reconciliation](./20261213-timeline-empirical-pilot.json) binds exact source
and result bytes. Local pre-execution commits prove local freezes; publication
records equivalent Git trees separately. Native PR state, exact-head Actions
and the final merge are external receiving evidence, not predictions embedded
in this pre-merge source snapshot.
