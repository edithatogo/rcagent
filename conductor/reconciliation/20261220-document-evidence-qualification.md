# Document evidence qualification follow-through — 20 December 2026

Repository: [edithatogo/rcagent](https://github.com/edithatogo/rcagent)  
Track: [19, document-evidence_20261202](../tracks/document-evidence_20261202/index.md)  
Issue: [#226](https://github.com/edithatogo/rcagent/issues/226)  
Implementation PR: [#294](https://github.com/edithatogo/rcagent/pull/294)  
Baseline: `d67809c75f63098746b282b7cbc45c784ffc74ee`  
Tested core source: `b620cdd787d1fcc155adaadb77152440faa2178f`

This increment implements and tests bounded ingestion/evidence and measurement
changes. It also executes additional native/OCR and pinned-postprocessor
experiments. DE03–DE06 are not declared complete: broader public payload evaluation,
difficult-document model comparisons and supported-device qualification still
need observed evidence. Publication is an implementation handoff, not receiving,
integration, release or clinical acceptance.

## Implementation and TDD

The opt-in `doclang_projection` profile 1.1 extends the existing flat-page
projection to small literal tables. Profile 1.0 behavior remains available.
The extension validates raw-cell occupancy and computed-grid agreement, emits
merged cells once, preserves empty cells, header flags and literal UTF-8 slices,
and rejects ragged, overlapping, cross-page, rich/nested/form and unsupported
transform cases. A table-level box is never substituted for a missing cell box.

The new in-memory `document_information_loss.compare_document_text` composes
unchanged D1 extraction and optional existing linkage/D2. It records original
and derived byte witnesses, multiplicity-sensitive dates, clocks, quantities,
units, polarity and attribution, full observations and local contexts. Failed,
missing, unsupported and truncated extraction results keep their reference
denominators without becoming completed scores. Empty completed text measures
supported-feature loss. Zero reference denominators yield null fractions.

An independent reviewer reproduced two defects against the initial source:
introduced chronology pairs could disappear when the reference denominator was
zero, and content changes could be mistaken for reading-order changes. Both were
fixed with actual RED/GREEN probes. Reading order now requires unchanged context
multisets; introduced-pair counts remain separate from zero-denominator retention.
Unknown or ambiguous cases are unavailable rather than measured zero.

| Check | Observed result | Scope |
| --- | --- | --- |
| Projection/table plus existing grounding tests | 200 passed; 99.07% branch-enabled coverage | Software contracts |
| Information-loss tests | 35 passed; 97.55% branch-enabled coverage | Software contracts |
| Independent acceptance probes | 2 RED failures on original source; 2 GREEN on correction | Reviewer-identified defects |
| PubTables audit tests | 5 passed after RED | Metadata parser/accounting |
| Raw replay tests | 4 passed after RED; independently repeated | Replay denominator boundaries |
| Modality harness tests | 6 passed after RED; independently repeated | Frozen grid, failure accounting, empty artifact gate |

Test counts are not independent document samples. The existing runtime locks,
D1/D2 algorithms, inference producers and document runner remain unchanged.

## Executed experiments and complete denominators

### Pinned native DocLang table compatibility

The [native table receipt](../../evaluation/results/doclang-tables-20261220/native-runtime/attempt2/README.md)
uses Python 3.12.16, docling-core 2.109.0 and doclang 0.10.1 under the
unchanged optional postprocessing lock. All 37 installed distributions matched;
4,767 RECORD-hashed files and the exact upstream deserializer/model sources were
checked. The reviewed upstream revision is
`b33fc1ff4fed61061c09c2fd84e9b6e304d363d3`.

Ten frozen XML software cases include five upstream MIT fixtures, two declared
coordinate derivatives and three authored controls. Native deserialization
completed 9/10, with the unescaped-XML control failing as expected. Profile 1.0
rejected all nine available exports. Profile 1.1 accepted 3/10 total slots
(3/3 prespecified positives), rejected six and retained one unavailable export.
All thirty native/profile ledgers remain visible.

The accepted tables contain seventeen physical cells over twenty logical slots.
Literal text/topology and all fresh byte intervals match; every unavailable cell
box remains null. A ragged native export has three literal cells but a four-slot
computed grid; the projection rejects the manufactured filler. Cross-page and
rich/form inputs remain explicit negatives. These cases do not authenticate
PDF pixels or measure image-to-DocLang generation.

The earlier setup interruption is retained separately and was not counted as a
successful runtime or model call.

### Historical raw-text replay

The [replay receipt](../../evaluation/results/document-loss-replay-20261220/README.md)
scores twelve existing original/derived pairs from the six-page pilot, with all
78 source identities unchanged. It makes no new extraction/model call and
normalises no text.

In this raw line-wrapped view, the older fixtures provide no supported D1-field
or chronology-pair reference denominator. Retention fractions stay null. Derived
D2 produces zero annotations against six reference annotations per arm and
retains its unsupported-clause reasons. The older 23/23 known-slot and seven
abstention result remains scoped to its declared paragraph reconstruction.
The new observation is a raw-input/parser compatibility limit, not measured
clinical information loss and not a justification for a larger model.

### Four synthetic PDF variants and fixed existing OCR

The [new experiment](../../evaluation/results/document-modalities-20261220/README.md)
freezes native prose, image-only, mixed native/image and literal-table documents.
There is one authored fact/style family and two process repetitions.
Three prose renderings are byte-identical; all four variants reuse the facts.
The image-only case is a synthetic raster-in-PDF, not a physical scan.

All sixteen corrected-plan slots completed and were scored: eight native PDFium
extractions and eight pretrained Tesseract recognitions. The original plan's
empty artifact was rejected before any child; that plan, all sixteen unattempted
slots and the later corrected freeze remain distinct. All 54 frozen input
identities were unchanged before and after extraction/scoring.

| Supported measure, eight attempts per arm | Native PDFium | Existing OCR |
| --- | ---: | ---: |
| Dates retained | 20/32 | 26/32 |
| Clocks retained | 8/16 | 16/16 |
| Quantities retained | 12/16 | 14/16 |
| Introduced quantities | 0 | 2 |
| Units retained | 12/16 | 16/16 |
| Polarity signatures retained | 12/18 | 18/18 |
| Attribution signatures retained | 16/24 | 24/24 |
| Local contexts retained | 20/32 | 24/32 |
| Chronology pairs retained | 4/8 | 0/8 |
| Whitespace-view exact transcripts | 4/8 | 0/8 |

Native prose and table preserve every supported downstream observation in both
repeats. Native image-only text is empty; mixed-page extraction loses the raster
event clauses. OCR preserves more characters but corrupts the RN actor syntax
and timestamp. The table's literal `2 g` becomes `2 9g`, which unchanged D1
interprets as 9 g. Unit retention alone therefore misses a wrong-value error.

The supported D1 attribution totals concern patient prose and do not certify the
damaged RN actor. Table polarity/attribution reference denominators are zero,
not perfect scores. Reference D2 itself abstains on unsupported patient/table
clauses. This is extraction-induced loss interacting with fixed parser contracts,
not a new Track 20 temporal comparison or a clinical-performance estimate.

The installed recognizer is Tesseract 5.5.0 with exact English traineddata
SHA256 `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2`.
Its upstream traineddata revision and training membership remain unknown.
The executable, configuration, libraries, installed data, licence notices,
processed rasters, full TSV, line rectangles/confidences and transcript bytes are
retained. OCR rectangles use the processed top-left pixel frame; an inverse glyph
mapping is not claimed.

### Official IAM handwritten lines

The [eight-line public experiment](../../evaluation/results/document-handwriting-iam-20261220/README.md)
uses IAM Handwriting Database 3.0 from author-authorized Zenodo record 19003721,
record revision 4, under CC-BY-NC-4.0. The complete 683,448,320-byte line archive
was streamed once and verified against its publisher digest, with retained
SHA256 `c4851f568bafcc95817a82da575046d58ce0eeb3e961d4507460ff7eb57a2348`.
Eight selected original PNGs are retained unchanged; the full archive is not
redistributed. Source annotations, split metadata and a path-specific NC notice
remain separate from the repository code licence. The MIT-labelled/resized
Teklia Hub mirror was excluded.

The complete official task audit covers 6,161 training, 900 first-validation,
940 second-validation and 1,861 test lines. All six split-pair comparisons have
zero shared exact line IDs, forms, writers and full-line texts. This does not
exclude shared longer passages or establish pretrained training cleanliness.
The selected test lines are now visible development data: eight writers/forms,
one source prefix, 368 reference characters. Selection preceded OCR and no
failed line was replaced.

All eight fixed existing Tesseract calls ran once. Six produced usable
transcripts and two returned `OCR produced no usable text`; zero were exact.
Completed-output character edits are **124/279 (44.44%)**. The two failed lines
retain 89 reference characters as a separately labelled failure-equivalent
penalty: **213/368 (57.88%)** across all slots. The latter is not a measured
edit distance on nonexistent transcripts. No D1/D2 or clinical score is
computed on these public lines.

Original PNGs, processed PNGs and raw TSV survive all eight attempts. The six
completed outputs retain declared deskew and processed-frame rectangles.
The two failed outputs lack a returned deskew angle and parsed-coordinate
object; changed processed dimensions are observed but no transform is inferred.
Parent-form images were not acquired, so inverse pixel/glyph alignment remains
unproven. This negative result establishes a deficiency on this fixed small
sample, not general handwriting support or a population performance estimate.

The corrected experiment plan is
`1af60df9306bfd9c99a7694927d998665342205eb89a6617c21d867c82cd8c4a`.
Independent pre-execution review found two unknown-execution accounting errors:
actual RED was two failed assertions and one passing control, with no OCR calls.
The unchanged probe passed after correction and before the eight calls.
Both plans, original HOLD, exact source snapshots and final outputs remain
retained. Public data use the existing general process capture primitive, not
the generated-synthetic-only document runner or loss-evaluator gate.

## Data admission and model selection

The [PubTables audit](../../evaluation/results/document-data-audit-20261220/README.md)
verified both exact original filelist archives at
`bsmock/pubtables-1m@35b1c097807e0b07ec5313879b85956b7b3890db`.
All eight lists and 3,045,894 entries were traversed, including repeated image
inventories. They represent 575,305 detection pages and 947,642 table crops.
There are no invalid/duplicate list rows or cross-split PMC parent-ID overlaps.
Matching detection/structure splits share 190,137/24,005/23,573 parents, so these
tasks are not independent corpora. Filename grouping does not establish semantic
deduplication or absence from pretrained training.

That is metadata admission and audit, not table/image payload evaluation.
The existing 963-page DocLayNet patent training development slice remains scoped
and known-overlapping. ViDoRe source metadata mislabels two Springer books;
primary CC-BY-4.0 frontmatter and third-party exceptions are retained. Unpinned
Dataset Viewer observations are not rewritten as pinned native decoding.
OmniDocBench source rights, Docling-DPBench licence conflicts and the synthetic
DocLang OCR training conversion remain explicit admission limits.

The [existing dataset register](../research/cognitive-autopsy/component-datasets.json)
and [existing model register](../research/cognitive-autopsy/timeline-model-candidates.json)
are extended rather than duplicated. The [model discovery receipt](../../evaluation/results/document-qualification-20261220/model-discovery.json)
pins TrOCR-small-printed, PP-DocLayout-S and PaddleOCR-VL-1.6. TrOCR is held for
unresolved weight licence; the other entries retain exact publisher declarations,
runtime gaps and unknown training overlap. No discovered weight was acquired or
executed. Existing Granite pins remain unchanged.

The newly observed OCR residuals justify a matched pinned-500M challenge first.
They do not automatically justify 2B/4B or a visual retriever. Retrieval requires
its own admitted query/page relevance reference and a measured text-retrieval
miss. No new parser, conversion framework or inference pipeline was introduced.

The [handwritten-model supplement](../../evaluation/results/document-qualification-20261220/handwriting-model-discovery.json)
pins `microsoft/trocr-small-handwritten@b4648cfa171985a6745f37ddd637e98c0da958ac`.
Its card discloses IAM fine-tuning but no exact line/writer training partition.
The pinned tree/card supplies no weight licence; the 245,933,041-byte weight is
not acquired and its SHA256 remains null. It stays held. Official split
disjointness cannot be substituted for this model-specific overlap check.

## Resources, provenance and device limits

Extraction fidelity, downstream retention and resource measurements have
different denominators and remain separate.

| Local observation | Measured value | Boundary |
| --- | --- | --- |
| Native PDFium median | 0.0381 s | In-main producer time; eight calls, including empty/incomplete extraction |
| Existing OCR median | 0.7046 s | In-main producer time, including runtime verification |
| Existing OCR seam median | 0.5659 s | Existing extract_image call only |
| Native/OCR throughput | 20.6470 / 1.4088 completed outputs per in-main second | Eight slots per arm; includes empty/incomplete-content outputs, excludes startup |
| IAM line capture median | 0.555956 s | All eight calls including the two failures; process launch/output capture included |
| IAM throughput | 1.632430 attempted / 1.224323 completed outputs per batch second | Eight-slot 4.900668 s orchestration; no accuracy credit for completion |
| IAM producer self / child peak RSS ranges | 48,316,416–48,357,376 / 27,885,568–28,020,736 bytes | Separate non-additive high-water observations |
| IAM complete archive acquisition | 470.718337 s; 40,869,888 bytes self RSS | Source acquisition only, excluded from extraction/scoring |
| Native/OCR producer self peak RSS | 54,710,272 bytes each | Process high-water observation, not equal incremental memory |
| OCR child peak RSS | 43,884,544–44,138,496 bytes | Separate child high-water; not added to self peak |
| Native DocLang completed cases | 2.326–5.660 s; about 102–103 MB RSS | Native postprocessor software fixtures, no model |
| PubTables metadata traversal | 16.453 s; 552,497,152 bytes RSS | Metadata parsing/grouping, not extraction |

The modality README corrects overbroad frozen timer-label strings additively:
producer timers start inside main and exclude interpreter startup/top-level
imports. Raw receipts are preserved. Projection-call timing also includes result
handling, successful text writes and expected-value checks. Native child RSS is
unmeasured. No unsupported cold-start, population p95 or combined-memory estimate
is produced.

Every selected original PDF/page, derived text, raw OCR/native export, declared
transform, model/runtime identity and provenance witness is retained separately.
Raw CRLF and zero-length outputs are not rewritten. Software-fixture page witnesses
are explicitly non-raster; table coordinates do not become measured glyph boxes.
No private clinical data entered the workspace experiment or public infrastructure.

The [500M local feasibility check](../../evaluation/results/doclang-tables-20261220/model-runtime-feasibility.json)
found a concrete capacity blocker under existing controls. Seven required model
artifacts total 1,166,725,039 bytes; the downloader also requires 4 GiB free after
acquisition. Even an empty available tmpfs is 235,990,959 bytes too small for that
minimum, before the runtime. Existing memory/disk/network guards were not weakened.
Historical successful calls remain historical evidence.

The [reviewed optional CPU experiment](../../evaluation/results/document-modalities-docling-20261220/README.md)
reuses the same pinned 500M, exact runtime locks, bounded downloader, native
producer/postprocessor, existing runner and new projection/scorer. It freezes
eight inference and eight strict-post slots on the same four synthetic variants.
Missing, failed, truncated and unsupported outcomes keep their denominators;
all partial bytes remain. The reviewer found complete-looking files could be
credited after a failed inference/post process; two actual RED assertions became
GREEN after requiring both existing capture ledgers. The final composition has
54 passing tests and 98.42% combined source coverage.

It was published at `2271b4b21577985b4180c0a30b0ea6a877a529ee` and triggered
once with the dedicated PR label. [Run 50628358310](https://github.com/edithatogo/rcagent/actions/runs/50628358310)
is on standard public `ubuntu-24.04`, with read-only contents, no repository
secrets, exact head checkout and failure-artifact retention. At the recorded
13:03:43 UTC observation it was queued, with no assigned runner, no steps and
zero artifacts. No inference, setup success, model timing or hardware support
is inferred. A single unavailable job-log read is retained as a queue observation.

Actual supported-laptop and free-public-CPU qualification require completed
receipts on those targets. The connected executable is a Linux workspace,
not a verified laptop session. Local measurements and a queued public job do
not establish target support. Later native/OCR-versus-hosted timing comparisons
must also identify that the hosts differ.

## Independent review and full repository gate

Three agent roles cover acceptance, evidence integrity and safety/privacy.
Original findings, authored-component exclusions, independent RED/GREEN evidence
and exact-source follow-ups remain in the
[panel directory](../../evaluation/results/document-qualification-20261220/panel/).
The independent reviewer audited all 158 native-runtime indexed files, all 38
replay files and all 142 modality files. The modality audit additionally verified
60 OCR artifacts, 37 distributions/13,693 installed-file hashes, all sixteen
ledgers/comparisons and eight raw OCR sidecar bundles. The [IAM result review](../../evaluation/results/document-qualification-20261220/panel/acceptance-handwriting-result.json)
checks all 126 indexed files, the unchanged 42 plan/60 recognizer artifacts,
eight actual execution records and independent character-distance arithmetic.
Its authoritative receipt clarifies that child RSS includes all producer child
processes, including the version probe. Hosted preparation review checks all
23 indexed files and 34 protocol pins; it is distinct from runtime acceptance.

This is independent engineering authorship review, not independent human,
clinical or statistical validation. Shared task/model context and shared runner
machinery can produce correlated errors.

[Full validation](../../evaluation/results/document-qualification-20261220/full-validation.json)
at the stated core commit passed Ruff, formatting, ty, strict basedpyright,
zero legacy type debt, Bandit, Vulture, repository governance and 7/7 deterministic
regression cases. The full test outcome is **7,030 passed, 59 failed, 11 skipped**,
with **94.85%** branch-enabled coverage. The test gate is **failed**.

A focused replay of all 59 failed node IDs on unchanged baseline
`d67809c75f63098746b282b7cbc45c784ffc74ee` produced 57 failures and two
passes. All 52 Unix-socket failures and two workflow assertions reproduce;
three of five deadline-only Hypothesis failures also reproduce. No test,
deadline, network permission or unrelated track was changed to hide these.
Earlier setup interruptions and the initial malformed replay node selection
are retained. Hosted Quality and focused qualification were still queued at the
recorded core-head observation. This diagnosis does not waive required checks.

## Work-package disposition and receiving boundary

- **DE03 partial:** bounded native/table compatibility and synthetic native/OCR
  evidence advanced; new matched 500M extraction, broader documents/coordinates
  and actual target devices remain unqualified.
- **DE04 partial:** complete filelist split audit, exact rights discovery and
  an eight-line official IAM NC development admission/execution are complete
  within their declared scope. Broader table/layout/retrieval payloads, reference
  validity and pretrained overlap still gate wider public evaluations.
- **DE05 conditional:** measured OCR residuals support the reviewed, triggered
  fixed 500M comparison, whose queued state supplies no outcome yet. The compact
  handwriting candidate is held for weight rights/training partitions.
  Larger/layout/visual-retrieval candidates require their own
  demonstrated gap, lawful exact artifacts and matched denominators.
- **DE06 partial:** a tested loss evaluator and nonzero supported-field
  experiment are implemented. General clinical-information loss and actual
  laptop/free-runner performance remain unmeasured.

Track 19 owns ingestion and projection. Track 20 retains temporal model
comparisons; Track 12 retains the research questions and clinical interpretation.
The implementation PR is for the existing receiving agents. This task performs
no merge, integration, release or branch pruning.
