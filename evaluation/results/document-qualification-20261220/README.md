# Document evidence qualification — 20 December 2026

The implementation and executed evidence for Track 19 are published in
[PR #294](https://github.com/edithatogo/rcagent/pull/294). The
[Conductor reconciliation](../../../conductor/reconciliation/20261220-document-evidence-qualification.md)
states what changed, what was actually measured, the failed full-gate outcome,
and the remaining DE03–DE06 qualification work.

## Evidence map

| Evidence | Observed scope | Receipt |
| --- | --- | --- |
| Opt-in literal-table projection | Existing profile extended; no new parser | [Projection/test receipt](../doclang-tables-20261220/test-receipt.json) |
| Pinned native table deserialization | Ten software fixtures; nine exports; three accepted table projections | [Native runtime and complete outcomes](../doclang-tables-20261220/native-runtime/attempt2/README.md) |
| Loss evaluator | Existing D1/linkage/D2 composed; multiplicity, context, order and unavailable results | [Software validation](software-validation.json) |
| Historical raw replay | Twelve old pairs; no new extraction; zero supported field/pair denominators | [Raw replay](../document-loss-replay-20261220/README.md) |
| Native/OCR modalities | Sixteen calls; four PDFs, one fact family, two repeats; actual values/chronology loss | [Full matched experiment](../document-modalities-20261220/README.md) |
| Public IAM handwriting | Eight actual existing-OCR calls; six transcripts, two failures, zero exact; NC development only | [Source, split audit, outputs and limits](../document-handwriting-iam-20261220/README.md) |
| PubTables metadata | All eight filelists; complete source-ID split accounting | [Data audit and rights negatives](../document-data-audit-20261220/README.md) |
| Conditional model discovery | Three exact compact/targeted candidates; no weight/model execution | [Discovery receipt](model-discovery.json) |
| Handwritten candidate | Exact TrOCR-small-handwritten revision; weight rights and IAM training partition unresolved | [Held discovery supplement](handwriting-model-discovery.json) |
| Optional public CPU composition | 54 passing tests; 8+8 frozen slots; dedicated trigger once, queued at observation | [Reviewed composition](../document-modalities-docling-20261220/README.md) |
| Local model capacity | Unchanged acquisition reserves cannot fit available mounts | [500M feasibility receipt](../doclang-tables-20261220/model-runtime-feasibility.json) |
| Full repository validation | 7,030 passed, 59 failed, 11 skipped; 94.85% coverage; baseline diagnosis retained | [Full gate receipt and logs](full-validation.json) |

Native document text remains preferred where it meets the downstream task.
Nonempty mixed-page native text is not proof of complete extraction. The actual
OCR result `2 9g` demonstrates why value and unit retention must be separate.
Unsupported reference features retain null fractions; no denominator is silently
dropped or relabelled as perfect.

## Independent agent review

Original reviews remain immutable. Follow-ups identify the exact corrected source,
the tests/audits actually executed and the scope each reviewer abstained from.

| Review | Record |
| --- | --- |
| Original acceptance findings | [acceptance.json](panel/acceptance.json) |
| Actual independent RED | [acceptance-red-execution.json](panel/acceptance-red-execution.json) |
| Actual independent GREEN | [acceptance-green-execution.json](panel/acceptance-green-execution.json) |
| Source findings resolved; full gate held | [acceptance-followup.json](panel/acceptance-followup.json) |
| Final format/type delta | [acceptance-format-delta.json](panel/acceptance-format-delta.json) |
| Evidence integrity and follow-up | [Original](panel/evidence-integrity.json), [follow-up](panel/evidence-integrity-followup.json) |
| Safety/privacy and follow-up | [Original](panel/safety-privacy.json), [follow-up](panel/safety-privacy-followup-ef9eb562.json) |
| Twelve raw replay pairs | [acceptance-replay.json](panel/acceptance-replay.json) |
| Native tables, including timing correction | [acceptance-native-tables.json](panel/acceptance-native-tables.json) |
| Native review before timing correction | [Preserved original](panel/acceptance-native-tables-initial.json) |
| All 142 modality files and sixteen attempts | [acceptance-modalities.json](panel/acceptance-modalities.json) |
| Conditional exact model discovery | [acceptance-model-discovery.json](panel/acceptance-model-discovery.json) |
| Handwritten model rights/overlap hold | [acceptance-handwriting-model-discovery.json](panel/acceptance-handwriting-model-discovery.json) |
| Optional CPU preparation and actual failed-capture fix | [acceptance-hosted-preparation.json](panel/acceptance-hosted-preparation.json), [original HOLD](panel/hosted-capture-hold.json) |
| IAM public-data pre-execution gate | [Exact accepted plan](../document-handwriting-iam-20261220/pre-execution-review.json), [original HOLD](../document-handwriting-iam-20261220/review-superseded/pre-execution-hold.json) |
| IAM all 126 files and eight actual outcomes | [acceptance-handwriting-result.json](panel/acceptance-handwriting-result.json) |
| Full-gate failure accounting; gate remains red | [acceptance-full-gate.json](panel/acceptance-full-gate.json) |

Reviewer authorship exclusions, shared model/task context, null served-model
revision, common-code correlation and absence of human/clinical independence are
explicit. An interrupted independent test repeat remains in
[acceptance-table-attempt.json](panel/acceptance-table-attempt.json).

## Runtime and receiving limits

Original PDF/page bytes, raw/derived text, cell/line coordinates, declared
transforms, model/runtime artifacts and every planned attempt disposition are
kept in their experiment directories. Exact indexed bytes are not reformatted
after execution. Timer-label corrections are additive prose; they do not modify
the original observations.

The IAM source/processed PNG and TSV artifacts survive both no-usable-text
failures, but the existing adapter returned no deskew/parsed-coordinate objects
for those two slots. Those missing transforms remain unavailable. Selected IAM
images/transcriptions and derivatives retain their CC-BY-NC-4.0 notice; they are
not covered by the repository's code licence.

Passing focused software tests, ordinary Linux observations, prepared workflows
and queued hosted jobs do not qualify a laptop, free public CPU runner, full
document collection, unseen model benchmark or clinical use. The complete local
test gate is red; baseline/environment diagnosis does not waive it. Required
hosted checks and receiving decisions belong to the receiving agents. This task
does not merge, integrate, release or prune branches.
