# Delivery plan

## Continuous execution contract

Continue automatically across ready tasks, review and bounded rework; do not ask
for routine approval. A recommendation must identify evidence, remaining scope
and the safe default. Pause only an affected phase for an actual missing input
or reserved authority; preserve independent ready work. Existing track owners
retain scientific, clinical, policy and operational authority.

## Work packages

- [x] DE01: Register ownership, fit-gap, exact Granite candidates and labelled document sources.
- [x] DE02: Implement and review the bounded document/page/derived-text mapping validator.
- [~] DE03: Qualify exact Docling 500M runtime/artefacts on invented pages; compare native text first.
  **Bounded deterministic run-inspection aggregator added:** `summarise_document_runs()` in `tools/document_run_summary.py` (`tests/test_document_run_summary.py`, kept separate from frozen `tools/document_run.py`) validates `document-run-inspection-1.0` receipts without mutation, rejects duplicate `run_id` / `attempt_id` and tampered or unqualified-flag-flipped receipts, preserves all eight disposition denominators and execution-observed counts, and emits a permutation-invariant SHA-256 `summary_fingerprint`. Actual matched 500M extraction, broader layouts, target-device measurements, and clinical qualification remain open; DE03 stays `[~]`.
- [~] DE04: Admit layout/table/retrieval datasets and audit training/split overlap.
  **Bounded deterministic split-audit aggregator added:** `audit_doclaynet_splits()` in `tools/doclaynet_split_audit.py` (`tests/test_doclaynet_split_audit.py`, kept separate from frozen `tools/doclaynet_admission.py`) replay-verifies `doclaynet-page-inspection-1.0` receipt fingerprints, rejects duplicate `image_id` within a partition as well as tampered or unqualified-flag-flipped receipts, detects all cross-partition `family_fingerprint` / `image_id` / `publisher_page_hash` / `image_sha256` / `pdf_sha256` overlaps without dropping pages or annotations, preserves per-partition and total denominators, and emits a permutation-invariant SHA-256 `result_fingerprint`. Broader dataset payloads, pretrained-overlap audits, and empirical/clinical qualification remain open; DE04 stays `[~]`.
- [ ] DE05: Measure 2B challenger, targeted Vision and visual retrieval only for residual errors.
- [~] DE06: Measure ingestion-induced timeline loss and actual laptop/Actions resources.
  **Bounded deterministic aggregator added:** `summarise_document_loss()` in `tools/document_information_loss.py` (`tests/test_document_information_loss.py`) replay-verifies `document-information-loss-1.0` receipt fingerprints, rejects duplicate `case_id` / tampered / invalid / clinical-claim receipts, preserves all extraction, downstream, reading-order, and chronology failure denominators with zero-denominator `None` fractions, and produces a permutation-invariant SHA-256 `summary_fingerprint`. Broader independent families, clinical-information validity, and target-device measurements remain open; DE06 stays `[~]`.

## 20 December implementation and measurement follow-through

[PR #294](https://github.com/edithatogo/rcagent/pull/294) contains the
[20 December reconciliation](../../reconciliation/20261220-document-evidence-qualification.md).
The implementation is published for review; merging, integration, releases and
branch pruning remain with the other agents.

| Package | Observed advance | Remaining qualification |
| --- | --- | --- |
| DE03 | Opt-in profile 1.1 literal tables; actual pinned Docling-core/doclang deserialization on ten software fixtures; native/OCR comparison on four synthetic PDF variants | New matched 500M extraction on the harder pages, broader layouts, authentic coordinate alignment and actual devices |
| DE04 | Complete PubTables filelist/source-ID split audit; eight official IAM line images admitted and evaluated under NC terms; exact rights/revision negatives retained | Broader table/layout/retrieval payloads, reference validity, family/near-duplicate and pretrained-overlap controls |
| DE05 | Exact compact OCR/layout and targeted VLM discovery; synthetic and real-line OCR residuals measured; reviewed fixed 500M public CPU experiment triggered once | Actual 500M outputs and review; lawful compact handwriting challenger; larger models and visual retrieval remain conditional |
| DE06 | New multiplicity/context-sensitive loss evaluator composed from unchanged D1/linkage/D2; twelve raw historical pairs and sixteen matched synthetic attempts; eight public handwriting calls scored separately for character fidelity | Broader independent families, clinical-information validity, supported laptop and completed free public CPU measurements |

The [pinned native table exercise](../../../evaluation/results/doclang-tables-20261220/native-runtime/attempt2/README.md)
retains all ten native attempts and both ten-slot profile comparisons. Nine
native exports completed; the malformed XML control failed. Profile 1.1 accepts
the three prespecified plain-table positives, rejects six available unsupported
exports and retains one unavailable export. Exact literal cells, empty/merged
cells and UTF-8 intervals are preserved; missing cell coordinates remain null.
These software fixtures are not image-to-text model runs or pixel qualification.

The [raw six-page replay](../../../evaluation/results/document-loss-replay-20261220/README.md)
keeps all twelve original/native-or-model pairs without normalising text. The
older line-wrapped fixtures yield zero supported D1 field and chronology-pair
reference denominators in this raw view. Fractions remain null. The historical
23/23 known-slot result remains valid for its declared reconstructed-paragraph
view; it does not become a raw-text fidelity or clinical-loss result.

The [four-variant comparison](../../../evaluation/results/document-modalities-20261220/README.md)
has one authored content family, four PDFs, two process repeats and sixteen
completed extraction/scoring attempts: eight native calls and eight pretrained
Tesseract calls. Three prose variants render identically. Native text preserves
all supported downstream observations on the prose/table pages, omits image-only
content and loses raster event clauses on the mixed page. OCR retains more text,
but its actor/timestamp changes lose all eight supported chronology pairs and a
table error introduces two repeated wrong quantities. The table's unsupported
polarity/attribution reference denominators stay zero. The original rejected
plan, its sixteen unattempted slots and the corrected freeze all remain visible.


The [official IAM handwriting slice](../../../evaluation/results/document-handwriting-iam-20261220/README.md)
adds eight original line images from eight writers/forms under CC-BY-NC-4.0,
after a complete source-archive digest and official split audit. All eight fixed
existing-OCR calls ran once: six yielded transcripts, two yielded no usable text,
and zero were exact. Completed-only edits are 124/279 characters; the separately
labelled failure-inclusive total is 213/368. These public lines are visible
development data with unknown pretrained overlap. They are never passed through
the synthetic-only D1/D2 evaluator. Failed slots retain original/processed PNGs
and raw TSV but lack returned deskew/parsed-coordinate objects; no transform is
reconstructed. Whole-form/clinical/handwriting capability remains unqualified.

The [reviewed optional public CPU composition](../../../evaluation/results/document-modalities-docling-20261220/README.md)
was published at `2271b4b21577985b4180c0a30b0ea6a877a529ee` and
triggered once by its dedicated label on PR #294.
[Run 50628358310](https://github.com/edithatogo/rcagent/actions/runs/50628358310)
was queued at the recorded 13:03:43 UTC observation, with no assigned runner,
steps or artifacts. Eight inference and eight strict-post slots are frozen.
Run creation is not model execution or free-runner qualification. Independent
pre-execution review fixed failed-process credit and retained its original RED.

[Full software validation](../../../evaluation/results/document-qualification-20261220/full-validation.json)
at core source b620cdd787d1fcc155adaadb77152440faa2178f passed all static,
typing, governance and seven deterministic regression checks. Pytest recorded
7,030 passed, 59 failed and 11 skipped with 94.85% branch-enabled coverage.
Replaying all 59 failed nodes on the unchanged baseline reproduced 57 failures
and two passes: 52 denied-Unix-socket failures, two existing workflow assertions
and three of the five timing-only failures. The full gate remains failed; this
diagnosis does not waive it. Separate focused projection, loss and experiment
checks passed, and independent agent reviews retain their original findings and
exact-source resolutions.

No runtime, complete dataset collection or clinical capability is promoted. The actual
local 500M capacity blocker is retained; no free-space reserve, permissions or
network control was weakened. Laptop and public-runner support require their
own completed receipts. DE03/DE04/DE06 remain partial and DE05 remains conditional.

## Receiving and review

The [13 December empirical pilot](../../reconciliation/20261213-timeline-empirical-pilot.md)
adds six original/native/Docling paired pages, six actual 500M generations and
six strict postprocessing attempts. All three text conditions recover 23 of 23
known slots and abstain on seven unknowns, with zero ingestion-induced loss on
this one easy authored style family. DE06 advances to partial because this is
an actual downstream comparison; broader errors and repeated laptop/Actions
resource measurements remain open. The independent replay verifies source
identities, output hashes and exact supporting spans.

The [complete document result](../../../evaluation/results/document-timeline-pilot-20261213/README.md)
records measured container memory and timing. DE05 remains conditional: this
fixture demonstrates no residual that would justify running 2B, Vision 5.0 or
visual retrieval. Freeze a separate difficult-document challenge before adding
those candidates; do not tune on this visible result or infer clinical accuracy.

### Earlier engineering checkpoint

The [13 December follow-up](../../reconciliation/20261213-document-timeline.md)
implements the reviewed flat-page DocLang projection and a reusable exclusive
synthetic runner. Their archived replay/exercise retains exact inputs and all
attempt outcomes. This closes the bounded mapping and reusable-runner engineering
gaps identified below; broader transforms/documents and repeated target-device
measurements keep DE03 partial. No new model inference was performed.

DE04 now has one scoped development admission: 963 patent pages and 13,677 human
layout annotations from a pinned DocLayNet training shard. All images were
decoded and checked at 1025 by 1025 pixels. The inventory retains 121 conservative
original-filename groups; Footnote labels and all other document categories are
absent. Known DocLayNet training overlap prevents an unseen-test claim. Broader
layout/table/retrieval coverage, grouping/leakage audits and temporal references
remain open. See the [actual admission](../../../evaluation/results/doclaynet-development-20261213/README.md).

The 2 December bounded increment executed a native-PDF baseline on separately frozen,
invented pages and a pinned Docling 500M CPU feasibility run. This is
visible development evidence. Model weights, optional runtime, actual device,
budgets and outcomes receive separate records; neither a completed smoke run nor
software checks establish general document or clinical qualification. The source increment is received through PR #235; the native-document
lane supplied its probe, focused tests and synthetic fixture.

The [execution receipt](../../reconciliation/20261202-execution-followup.md)
records completed native extraction, the one completed 500M CPU attempt and
strict upstream DocLang deserialization. The bounded source-pixel mapping for
DocLang, broader challenge classes, immutable reusable attempt handling and
repeated target-device/optional Actions measurements were outstanding at that
2 December checkpoint. The 13 December increment supplies the bounded projection
and reusable runner; broader challenge classes and device measurements still
keep DE03 open. These observations do not promote runtime support.

The checkpoint required exclusive attempt/output paths and separation of
generation completion from unavailable timing metrics. The new runner implements
and tests these edges: nonpositive/nonfinite durations produce no throughput
value and an explicit reason while retaining output. The historical executed
scripts and their manifests remain unchanged.

DE01–DE02 received in [PR #228](https://github.com/edithatogo/rcagent/pull/228),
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
